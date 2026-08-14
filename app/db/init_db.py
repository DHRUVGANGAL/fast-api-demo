import logging

from sqlalchemy import text

from app.db.base import Base
from app.db.session import engine

# Import all models so their tables are registered in Base.metadata
# before create_all / Alembic autogenerate runs.
import app.models.user        # noqa: F401
import app.models.product     # noqa: F401
import app.models.customer    # noqa: F401
import app.models.order       # noqa: F401

logger = logging.getLogger(__name__)


async def init_db() -> None:
    logger.info("Initialising database…")
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialisation complete.")


async def close_db() -> None:
    logger.info("Closing database connection pool…")
    await engine.dispose()
    logger.info("Database connection pool closed.")
