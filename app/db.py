import logging
import os
from typing import Any, Dict, List

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure

logger = logging.getLogger(__name__)


class MongoDBManager:
    def __init__(self) -> None:
        self.client: AsyncIOMotorClient | None = None
        self.database = None
        self.clean_collection = None
        self.rejected_collection = None

    async def connect(self) -> None:
        try:
            mongo_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
            database_name = os.getenv("MONGODB_DATABASE", "transport_db")

            self.client = AsyncIOMotorClient(mongo_url)
            self.database = self.client[database_name]
            self.clean_collection = self.database["transport_clean"]
            self.rejected_collection = self.database["transport_rejected"]

            await self.client.admin.command("ping")
            logger.info("Connected to MongoDB")
        except ConnectionFailure:
            logger.exception("Failed to connect to MongoDB")
            raise

    async def close(self) -> None:
        if self.client is not None:
            self.client.close()
            logger.info("MongoDB connection closed")

    def _ensure_connected(self) -> None:
        if self.clean_collection is None or self.rejected_collection is None:
            raise RuntimeError("Database is not connected")

    async def has_any_data(self) -> bool:
        self._ensure_connected()
        clean_count = await self.clean_collection.count_documents({})
        rejected_count = await self.rejected_collection.count_documents({})
        return (clean_count + rejected_count) > 0

    async def insert_clean_records(self, records: List[Dict[str, Any]]) -> int:
        if not records:
            return 0
        self._ensure_connected()
        result = await self.clean_collection.insert_many(records)
        return len(result.inserted_ids)

    async def insert_rejected_records(self, records: List[Dict[str, Any]]) -> int:
        if not records:
            return 0
        self._ensure_connected()
        result = await self.rejected_collection.insert_many(records)
        return len(result.inserted_ids)

    async def get_peak_hours(self) -> List[Dict[str, Any]]:
        self._ensure_connected()
        pipeline = [
            {
                "$group": {
                    "_id": {"hour": {"$floor": {"$divide": ["$arrival", 3600]}}},
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"count": -1}},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        result: List[Dict[str, Any]] = []
        async for doc in cursor:
            result.append({"hour": doc["_id"]["hour"], "count": doc["count"]})
        return result

    async def get_route_utilization(self) -> List[Dict[str, Any]]:
        self._ensure_connected()
        pipeline = [
            {"$group": {"_id": "$line_id", "trips": {"$sum": 1}}},
            {"$sort": {"trips": -1}},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        result: List[Dict[str, Any]] = []
        async for doc in cursor:
            result.append({"line_id": doc["_id"], "trips": doc["trips"]})
        return result

    async def get_top_stops(self) -> List[Dict[str, Any]]:
        self._ensure_connected()
        pipeline = [
            {"$group": {"_id": "$stop_id", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 10},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        result: List[Dict[str, Any]] = []
        async for doc in cursor:
            result.append({"stop_id": doc["_id"], "count": doc["count"]})
        return result

    async def get_daily_volume(self) -> List[Dict[str, Any]]:
        self._ensure_connected()
        pipeline = [
            {"$group": {"_id": "$operating_day", "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        result: List[Dict[str, Any]] = []
        async for doc in cursor:
            result.append({"operating_day": doc["_id"], "count": doc["count"]})
        return result

    async def get_duration_distribution(self) -> List[Dict[str, Any]]:
        self._ensure_connected()
        pipeline = [
            {"$project": {"duration": {"$subtract": ["$trip_arrival", "$trip_departure"]}}},
            {
                "$group": {
                    "_id": {"$floor": {"$divide": ["$duration", 600]}},
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"_id": 1}},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        result: List[Dict[str, Any]] = []
        async for doc in cursor:
            bucket = int(doc["_id"])
            result.append(
                {
                    "bucket_start_seconds": bucket * 600,
                    "bucket_end_seconds": (bucket + 1) * 600,
                    "count": doc["count"],
                }
            )
        return result

    async def get_avg_trip_duration(self) -> Dict[str, Any]:
        self._ensure_connected()
        pipeline = [
            {
                "$project": {
                    "duration": {"$subtract": ["$trip_arrival", "$trip_departure"]}
                }
            },
            {"$group": {"_id": None, "avg_duration": {"$avg": "$duration"}}},
        ]

        cursor = self.clean_collection.aggregate(pipeline)
        docs = await cursor.to_list(length=1)
        if not docs:
            return {"avg_duration": 0}
        return {"avg_duration": docs[0]["avg_duration"]}
