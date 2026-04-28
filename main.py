import logging
import os
import asyncio
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from app.db import MongoDBManager
from app.ingestion import seed_csv_if_empty
from app.routes import router

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("API_LOG_LEVEL", "info").upper(),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

db_manager = MongoDBManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application")
    await db_manager.connect()
    app.state.db = db_manager

    async def _seed_data() -> None:
        seed_result = await seed_csv_if_empty(db_manager, sample_rows=2000)
        app.state.seed_result = seed_result
        if seed_result.get("loaded"):
            logger.info("Startup CSV load completed: %s", seed_result)
        else:
            logger.info("Skipping startup CSV load: %s", seed_result.get("reason"))

    app.state.seed_result = {"loaded": False, "reason": "pending"}
    app.state.seed_task = asyncio.create_task(_seed_data())
    yield
    logger.info("Shutting down application")
    await db_manager.close()


app = FastAPI(
    title="Public Transport Data Pipeline",
    description="Simple ingestion, validation, cleaning, and analytics API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)
