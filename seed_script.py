import json
import random
from datetime import datetime, timedelta
import time
import secrets

COUNTRIES = [
    {"code": "NG", "name": "Nigeria"},
    {"code": "BJ", "name": "Benin"},
    {"code": "KE", "name": "Kenya"},
    {"code": "GH", "name": "Ghana"},
    {"code": "ZA", "name": "South Africa"},
    {"code": "EG", "name": "Egypt"},
    {"code": "ET", "name": "Ethiopia"},
    {"code": "TZ", "name": "Tanzania"},
    {"code": "MA", "name": "Morocco"},
    {"code": "AO", "name": "Angola"},
    {"code": "UG", "name": "Uganda"},
    {"code": "DZ", "name": "Algeria"},
    {"code": "SD", "name": "Sudan"},
    {"code": "TN", "name": "Tunisia"},
    {"code": "CI", "name": "Ivory Coast"},
]

FIRST_NAMES_MALE = [
    "john", "michael", "david", "james", "robert", "emmanuel", "daniel", "matthew", 
    "anthony", "william", "joseph", "charles", "thomas", "christopher", "oluwaseun",
    "chidi", "okonkwo", "abubakar", "ibrahim", "muhammad", "ahmed", "ali", "omar",
    "kofi", "kwame", "kiprop", "teshome", "abebe", "kipngenet", "samuel", "joshua",
    "andrew", "richard", "joseph", "simon", "peter", "paul", "mark", "stephen"
]

FIRST_NAMES_FEMALE = [
    "mary", "jennifer", "linda", "elizabeth", "barbara", "susan", "jessica", "sarah",
    "karen", "lisa", "nancy", "betty", "margaret", "sandra", "ashley", "kimberly",
    "emily", "donna", "michelle", "dorothy", "carol", "amanda", "melissa", "deborah",
    "stephanie", "rebecca", "sharon", "laura", "cynthia", "kathleen", "amy", "angela",
    "shirley", "anna", "brenda", "pamela", "emma", "nicole", "helen", "samantha"
]

LAST_NAMES = [
    "smith", "johnson", "williams", "brown", "jones", "garcia", "miller", "davis",
    "rodriguez", "martinez", "hernandez", "lopez", "gonzalez", "wilson", "anderson",
    "thomas", "taylor", "moore", "jackson", "martin", "lee", "perez", "thompson",
    "white", "harris", "sanchez", "clark", "ramirez", "lewis", "robinson", "walker",
    "young", "allen", "king", "wright", "scott", "torres", "nguyen", "hill", "flores",
    "okonkwo", "adeyemi", "chowdhury", "mutungi", "nkrumah", "dangote", "ibrahim"
]

def generate_uuid7():
    timestamp = int(time.time() * 1000)
    timestamp_bytes = timestamp.to_bytes(6, byteorder='big')
    random_bytes = secrets.token_bytes(10)
    random_bytes = bytearray(random_bytes)
    random_bytes[0] &= 0x0F
    random_bytes[0] |= 0x70
    uuid_bytes = timestamp_bytes + bytes(random_bytes)
    hex_uuid = uuid_bytes.hex()
    return f"{hex_uuid[0:8]}-{hex_uuid[8:12]}-{hex_uuid[12:16]}-{hex_uuid[16:20]}-{hex_uuid[20:32]}"

def get_age_group(age):
    if age <= 12:
        return "child"
    elif age <= 19:
        return "teenager"
    elif age <= 59:
        return "adult"
    else:
        return "senior"

def generate_profile():
    gender = random.choice(["male", "female"])
    first_names = FIRST_NAMES_MALE if gender == "male" else FIRST_NAMES_FEMALE
    first_name = random.choice(first_names).capitalize()
    last_name = random.choice(LAST_NAMES)
    full_name = f"{first_name} {last_name}"
    
    country = random.choice(COUNTRIES)
    country_id = country["code"]
    country_name = country["name"]
    
    age = random.randint(1, 85)
    age_group = get_age_group(age)
    
    profile = {
        "name": full_name,
        "gender": gender,
        "gender_probability": round(random.uniform(0.70, 0.99), 2),
        "age": age,
        "age_group": age_group,
        "country_id": country_id,
        "country_name": country_name,
        "country_probability": round(random.uniform(0.60, 0.99), 2)
    }
    return profile

def generate_seed_data():
    profiles = []
    seen_names = set()
    seen_ids = set()
    
    for i in range(2026):
        while True:
            profile = generate_profile()
            if profile["name"] not in seen_names:
                seen_names.add(profile["name"])
                break
        
        profile["id"] = generate_uuid7()
        
        base_date = datetime(2026, 1, 1)
        random_days = random.randint(0, 120)
        profile["created_at"] = (base_date + timedelta(days=random_days)).isoformat() + "Z"
        
        profiles.append(profile)
    
    return profiles

if __name__ == "__main__":
    data = generate_seed_data()
    with open("seeds.json", "w") as f:
        json.dump(data, f, indent=2)
    print(f"Generated {len(data)} profiles in seeds.json")