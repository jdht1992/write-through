from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

# DATABASE_URL = "postgresql+asyncpg://postgres:password@localhost:5432/write_through"
DATABASE_URL = "sqlite+aiosqlite:///./database.db"


# Create an asynchronous engine with connection pooling
engine = create_async_engine(
    DATABASE_URL, pool_size=5, max_overflow=10, echo_pool=True, pool_recycle=3600
)

# Create an asynchronous session factory
async_session = async_sessionmaker(bind=engine, expire_on_commit=False)


async def create_all_tables():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
