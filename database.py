from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, String, Integer, Float, DateTime
from datetime import datetime

DATABASE_URL = "sqlite+aiosqlite:///./profiles.db"

Base = declarative_base()

def generate_uuid7():
    import time
    import secrets
    timestamp = int(time.time() * 1000)
    timestamp_bytes = timestamp.to_bytes(6, byteorder='big')
    random_bytes = secrets.token_bytes(10)
    random_bytes = bytearray(random_bytes)
    random_bytes[0] &= 0x0F
    random_bytes[0] |= 0x70
    uuid_bytes = timestamp_bytes + bytes(random_bytes)
    hex_uuid = uuid_bytes.hex()
    return f"{hex_uuid[0:8]}-{hex_uuid[8:12]}-{hex_uuid[12:16]}-{hex_uuid[16:20]}-{hex_uuid[20:32]}"

class Profile(Base):
    __tablename__ = "profiles"
    
    id = Column(String(36), primary_key=True, default=generate_uuid7)
    name = Column(String, unique=True, nullable=False)
    gender = Column(String, nullable=False)
    gender_probability = Column(Float, nullable=False)
    age = Column(Integer, nullable=False)
    age_group = Column(String, nullable=False)
    country_id = Column(String(2), nullable=False)
    country_name = Column(String, nullable=False)
    country_probability = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    async with async_session_maker() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)