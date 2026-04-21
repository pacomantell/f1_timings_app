import aiosqlite
from pathlib import Path
from backend.config import settings


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(settings.sqlite_db_path)
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db() -> None:
    async with aiosqlite.connect(settings.sqlite_db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        sql_path = Path(__file__).parent / "tables.sql"
        await db.executescript(sql_path.read_text())
        await db.commit()
