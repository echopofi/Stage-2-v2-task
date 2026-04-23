# Intelligence Query Engine

Backend API for Insighta Labs' demographic intelligence platform built with FastAPI, SQLAlchemy, and asyncio.

## Tech Stack

- **FastAPI** - Modern async web framework
- **SQLite** with aiosqlite - Async database operations
- **SQLAlchemy 2.0** - ORM with async support
- **httpx** - Async HTTP client for testing

## Project Structure

```
s2_v2/
├── main.py            # FastAPI application and endpoints
├── database.py        # SQLAlchemy models and database config
├── seed_script.py     # Seed data generator
├── seeds.json         # 2026 profiles seed data
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

## Setup

```bash
pip install -r requirements.txt
```

## Running the Server

```bash
uvicorn main:app --reload --port 8000
```

## Seed the Database

```bash
curl -X POST http://localhost:8000/api/seed
```

## API Endpoints

### 1. Get All Profiles

`GET /api/profiles`

Supports filtering, sorting, and pagination.

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| gender | string | "male" or "female" |
| age_group | string | "child", "teenager", "adult", "senior" |
| country_id | string(2) | ISO country code (NG, BJ, etc.) |
| min_age | int | Minimum age |
| max_age | int | Maximum age |
| min_gender_probability | float | Minimum gender confidence |
| min_country_probability | float | Minimum country confidence |
| sort_by | string | "age", "created_at", "gender_probability" |
| order | string | "asc" or "desc" |
| page | int | Page number (default: 1) |
| limit | int | Results per page (default: 10, max: 50) |

**Example:**

```
/api/profiles?gender=male&country_id=NG&min_age=25&sort_by=age&order=desc&page=1&limit=10
```

### 2. Natural Language Search

`GET /api/profiles/search`

Parse plain English queries into filters.

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| q | string | Natural language query |
| page | int | Page number (default: 1) |
| limit | int | Results per page (default: 10, max: 50) |

## Natural Language Query Parser

### Overview

The NL parser uses rule-based pattern matching to convert natural language queries into database filters. It employs regex patterns and keyword dictionaries to identify demographic attributes.

### Supported Keywords

#### Gender Terms

| Keyword | Filters To |
|---------|------------|
| male, males, man, men, boy, boys | gender="male" |
| female, females, woman, women, girl, girls | gender="female" |

#### Age Terms

| Keyword | Maps To (Parsing) | Stored Age Group |
|---------|-------------------|------------------|
| young | ages 16-24 | N/A (not stored) |
| teenagers, teen | ages 13-19 | age_group="teenager" |
| children, child | ages 0-12 | age_group="child" |
| adults, adult | ages 20-59 | age_group="adult" |
| seniors, senior, elderly | ages 60-100 | age_group="senior" |

#### Age Number Patterns

| Pattern | Example | Maps To |
|---------|---------|---------|
| "above X" | "above 30" | min_age=30 |
| "below X" | "below 25" | max_age=25 |
| "age X" / "aged X" | "age 25" | min_age=25, max_age=25 |

#### Country Patterns

| Pattern | Example | Maps To |
|---------|---------|---------|
| "from COUNTRY" | "from Nigeria" | country_id="NG" |

**Supported Countries:**

| Country | Code |
|---------|------|
| Nigeria | NG |
| Benin | BJ |
| Kenya | KE |
| Ghana | GH |
| South Africa | ZA |
| Egypt | EG |
| Ethiopia | ET |
| Tanzania | TZ |
| Morocco | MA |
| Angola | AO |
| Uganda | UG |
| Algeria | DZ |
| Sudan | SD |
| Tunisia | TN |
| Ivory Coast | CI |

### Parsing Logic Flow

1. **Input normalization** - Convert query to lowercase and strip whitespace
2. **Gender detection** - Scan for gender keywords using word boundary matching
3. **Age term detection** - Check for age category terms in order (young first, as it's most specific)
4. **Number extraction** - Apply regex patterns for "above", "below", "age X"
5. **Country extraction** - Use "from COUNTRY" pattern to extract country codes
6. **Filter combination** - Combine all detected filters (AND logic)

### Query Interpretation Examples

| Query | Parsed Filters |
|-------|---------------|
| "young males" | gender="male", min_age=16, max_age=24 |
| "females above 30" | gender="female", min_age=30 |
| "people from angola" | country_id="AO" |
| "adult males from kenya" | gender="male", age_group="adult", country_id="KE" |
| "male and female teenagers above 17" | age_group="teenager", min_age=17 |

### Error Handling

Queries that cannot be interpreted return:

```json
{
  "status": "error",
  "message": "Unable to interpret query",
  "page": 1,
  "limit": 10,
  "total": 0,
  "data": []
}
```

### Limitations and Edge Cases

1. **No implicit age groups**: "young" maps to 16-24 but is NOT stored as age_group - it uses min_age/max_age filters instead

2. **No compound OR logic**: "male OR female" is interpreted as requiring both (returns empty), as all filters use AND logic

3. **No age range parsing**: "ages 20-30" returns error (only "above X", "below X", "age X" supported)

4. **No partial country matching**: "from Nige" won't match Nigeria - full country name required after "from"

5. **No synonym handling**: Each keyword must match exactly - no "guy" for male, no "kid" for child

6. **Order-dependent age extraction**: If "young males above 30" - "above 30" overwrites young's range

7. **Case sensitivity in results**: Names in database may have mixed case but queries should use lowercase

8. **Single "from" only**: Multiple countries in one query will only use the first one

## Performance Considerations

1. **Indexed columns**: gender, age_group, country_id, age are indexed for filtering
2. **No full table scans**: All queries use indexed columns for filtering
3. **Pagination**: Default limit of 10, max 50 to prevent large result sets
4. **Async operations**: All database operations are async for concurrent request handling