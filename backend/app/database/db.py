from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from ..core.config import settings
from ..models.models import Base

engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def init_db():
    async with engine.begin() as c: await c.run_sync(Base.metadata.create_all)

async def get_db():
    async with SessionLocal() as s: yield s
