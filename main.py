from fastapi import FastAPI, Query, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db, init_db, Profile
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProfileResponse(BaseModel):
    id: str
    name: str
    gender: str
    gender_probability: float
    age: int
    age_group: str
    country_id: str
    country_name: str
    country_probability: float
    created_at: str

class ProfilesListResponse(BaseModel):
    status: str
    page: int
    limit: int
    total: int
    data: List[ProfileResponse]

class ErrorResponse(BaseModel):
    status: str
    message: str

class NLSearchErrorResponse(BaseModel):
    status: str
    message: str
    page: int
    limit: int
    total: int
    data: List

@app.on_event("startup")
async def startup():
    await init_db()

def load_seeds():
    try:
        with open("seeds.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

@app.post("/api/seed")
async def seed_database(db: AsyncSession = Depends(get_db)):
    seeds = load_seeds()
    
    result = await db.execute(select(Profile))
    existing = result.scalars().all()
    if existing:
        return {"status": "success", "message": "Database already seeded"}
    
    for seed in seeds:
        profile = Profile(
            id=seed.get("id", None),
            name=seed["name"],
            gender=seed["gender"],
            gender_probability=seed["gender_probability"],
            age=seed["age"],
            age_group=seed["age_group"],
            country_id=seed["country_id"],
            country_name=seed["country_name"],
            country_probability=seed["country_probability"],
        )
        db.add(profile)
    
    await db.commit()
    return {"status": "success", "message": f"Seeded {len(seeds)} profiles"}

@app.get("/api/profiles", response_model=ProfilesListResponse)
async def get_profiles(
    gender: Optional[str] = None,
    age_group: Optional[str] = None,
    country_id: Optional[str] = None,
    min_age: Optional[int] = None,
    max_age: Optional[int] = None,
    min_gender_probability: Optional[float] = None,
    min_country_probability: Optional[float] = None,
    sort_by: Optional[str] = None,
    order: Optional[str] = "asc",
    page: int = 1,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    if limit > 50:
        limit = 50
    if page < 1:
        page = 1
    if order not in ["asc", "desc"]:
        order = "asc"
    if sort_by not in ["age", "created_at", "gender_probability", None]:
        sort_by = None
    
    query = select(Profile)
    count_query = select(func.count(Profile.id))
    
    filters = []
    if gender:
        filters.append(Profile.gender == gender)
    if age_group:
        filters.append(Profile.age_group == age_group)
    if country_id:
        filters.append(Profile.country_id == country_id)
    if min_age is not None:
        filters.append(Profile.age >= min_age)
    if max_age is not None:
        filters.append(Profile.age <= max_age)
    if min_gender_probability is not None:
        filters.append(Profile.gender_probability >= min_gender_probability)
    if min_country_probability is not None:
        filters.append(Profile.country_probability >= min_country_probability)
    
    for f in filters:
        query = query.where(f)
        count_query = count_query.where(f)
    
    if sort_by:
        sort_column = getattr(Profile, sort_by, Profile.created_at)
        if order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(Profile.created_at.asc())
    
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    data = []
    for p in profiles:
        data.append(ProfileResponse(
            id=p.id,
            name=p.name,
            gender=p.gender,
            gender_probability=p.gender_probability,
            age=p.age,
            age_group=p.age_group,
            country_id=p.country_id,
            country_name=p.country_name,
            country_probability=p.country_probability,
            created_at=p.created_at.isoformat() + "Z" if p.created_at else None
        ))
    
    return ProfilesListResponse(
        status="success",
        page=page,
        limit=limit,
        total=total,
        data=data
    )

def parse_natural_query(q: str) -> dict:
    q = q.lower().strip()
    filters = {}
    
    gender_terms = {
        "male": ["male", "males", "man", "men", "boy", "boys"],
        "female": ["female", "females", "woman", "women", "girl", "girls"]
    }
    
    for gender, terms in gender_terms.items():
        for term in terms:
            if term in q:
                filters["gender"] = gender
                break
    
    age_terms = {
        "young": (16, 24, None),
        "teenagers": (13, 19, "teenager"),
        ("teenager",): (13, 19, "teenager"),
        "children": (0, 12, "child"),
        ("child",): (0, 12, "child"),
        "adults": (20, 59, "adult"),
        ("adult",): (20, 59, "adult"),
        "seniors": (60, 100, "senior"),
        ("senior",): (60, 100, "senior"),
        "elderly": (60, 100, "senior")
    }
    
    for term_key, (min_a, max_a, age_grp) in age_terms.items():
        term = term_key if isinstance(term_key, str) else term_key[0]
        if term in q:
            filters["min_age"] = min_a
            filters["max_age"] = max_a
            if age_grp:
                filters["age_group"] = age_grp
            break
    
    import re
    above_pattern = r"above\s*(\d+)"
    match = re.search(above_pattern, q)
    if match:
        filters["min_age"] = int(match.group(1))
    
    below_pattern = r"below\s*(\d+)"
    match = re.search(below_pattern, q)
    if match:
        filters["max_age"] = int(match.group(1))
    
    age_number_pattern = r"aged?\s*(\d+)"
    match = re.search(age_number_pattern, q)
    if match:
        age = int(match.group(1))
        filters["min_age"] = age
        filters["max_age"] = age
    
    from_country_pattern = r"from\s+([a-zA-Z]+)"
    match = re.search(from_country_pattern, q)
    if match:
        country_name = match.group(1).capitalize()
        country_codes = {
            "Nigeria": "NG", "Benin": "BJ", "Kenya": "KE", "Ghana": "GH",
            "South Africa": "ZA", "Egypt": "EG", "Ethiopia": "ET", "Tanzania": "TZ",
            "Morocco": "MA", "Angola": "AO", "Uganda": "UG", "Algeria": "DZ",
            "Sudan": "SD", "Tunisia": "TN", "Ivory Coast": "CI"
        }
        if country_name in country_codes:
            filters["country_id"] = country_codes[country_name]
        else:
            return None
    
    if not filters:
        return None
    
    return filters

@app.get("/api/profiles/search")
async def search_profiles(
    q: str = Query(..., min_length=1),
    page: int = 1,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    if not q or not q.strip():
        raise HTTPException(status_code=400, detail="Missing or empty parameter")
    
    parsed = parse_natural_query(q)
    if parsed is None:
        return {
            "status": "error",
            "message": "Unable to interpret query",
            "page": page,
            "limit": limit,
            "total": 0,
            "data": []
        }
    
    if limit > 50:
        limit = 50
    if page < 1:
        page = 1
    
    query = select(Profile)
    count_query = select(func.count(Profile.id))
    
    filters = []
    if "gender" in parsed:
        filters.append(Profile.gender == parsed["gender"])
    if "age_group" in parsed:
        filters.append(Profile.age_group == parsed["age_group"])
    else:
        if "min_age" in parsed:
            filters.append(Profile.age >= parsed["min_age"])
        if "max_age" in parsed:
            filters.append(Profile.age <= parsed["max_age"])
    if "country_id" in parsed:
        filters.append(Profile.country_id == parsed["country_id"])
    if "min_age" in parsed:
        filters.append(Profile.age >= parsed["min_age"])
    if "max_age" in parsed:
        filters.append(Profile.age <= parsed["max_age"])
    
    for f in filters:
        query = query.where(f)
        count_query = count_query.where(f)
    
    query = query.order_by(Profile.created_at.asc())
    
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    data = []
    for p in profiles:
        data.append(ProfileResponse(
            id=p.id,
            name=p.name,
            gender=p.gender,
            gender_probability=p.gender_probability,
            age=p.age,
            age_group=p.age_group,
            country_id=p.country_id,
            country_name=p.country_name,
            country_probability=p.country_probability,
            created_at=p.created_at.isoformat() + "Z" if p.created_at else None
        ))
    
    return ProfilesListResponse(
        status="success",
        page=page,
        limit=limit,
        total=total,
        data=data
    )

@app.get("/api/profiles/{profile_id}", response_model=ProfileResponse)
async def get_profile(
    profile_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Profile).where(Profile.id == profile_id))
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        gender=profile.gender,
        gender_probability=profile.gender_probability,
        age=profile.age,
        age_group=profile.age_group,
        country_id=profile.country_id,
        country_name=profile.country_name,
        country_probability=profile.country_probability,
        created_at=profile.created_at.isoformat() + "Z" if profile.created_at else None
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "message": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "Server failure"}
    )