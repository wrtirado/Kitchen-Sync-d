"""ORM models package.

Import model modules here as they are added so Alembic metadata stays complete.
"""

from app.db.session import Base

__all__ = ["Base"]
