from pymongo import MongoClient

from src.core.config import settings

mongo_client = MongoClient(
    settings.MONGODB_CONNECTION_STRING,
    uuidRepresentation="standard"
)