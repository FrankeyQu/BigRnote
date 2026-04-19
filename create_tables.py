"""
数据库表创建脚本
"""
import asyncio
from app.models.database import Base
from sqlalchemy.ext.asyncio import create_async_engine

async def create_tables():
    engine = create_async_engine('postgresql+asyncpg://bigrnote:BigRNote2024!@localhost:5432/bigrnote')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print('Tables created successfully!')

if __name__ == "__main__":
    asyncio.run(create_tables())
