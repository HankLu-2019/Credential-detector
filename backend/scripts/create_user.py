"""Usage: uv run scripts/create_user.py <username> <password> [role]
role defaults to 'developer'; use 'security_team' for reviewers.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.auth.auth import get_password_hash
from app.db.database import AsyncSessionLocal
from app.db import crud


async def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    username = sys.argv[1]
    password = sys.argv[2]
    role = sys.argv[3] if len(sys.argv) > 3 else "developer"

    async with AsyncSessionLocal() as db:
        existing = await crud.get_user_by_username(db, username)
        if existing:
            print(f"User '{username}' already exists.")
            sys.exit(1)
        user = await crud.create_user(db, username, get_password_hash(password), role)
    print(f"Created user '{user.username}' with role '{user.role}'")


asyncio.run(main())
