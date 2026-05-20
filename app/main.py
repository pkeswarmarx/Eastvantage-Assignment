import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import models
from .database import Base, engine
from .logging_config import configure_logging
from .routes import router


configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ready")
    yield
    logger.info("Application shutdown")


app = FastAPI(
    title="Address Book API",
    version="1.0.0",
    description="A small FastAPI address book with SQLite persistence.",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
