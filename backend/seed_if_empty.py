"""
Fills a new database with the demo accounts and complaints.
Does nothing when there is already a user, so it is safe in the build command.
"""
import asyncio
import subprocess
import sys

from sqlalchemy import func, select

from app.database import AsyncSessionLocal, engine
from app.models.user import User

SCRIPTS = ["seed.py", "seed_vendor.py", "seed_demo.py", "seed_vendor_complaints.py"]


async def count_users() -> int:
    async with AsyncSessionLocal() as db:
        users = await db.scalar(select(func.count(User.id)))
    await engine.dispose()
    return users


if asyncio.run(count_users()):
    print("The database already has users, nothing to add")
else:
    for script in SCRIPTS:
        subprocess.run([sys.executable, script], check=True)
