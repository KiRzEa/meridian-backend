from src.infrastructure.database.mongo.client import mongo_client
from src.core.config import settings

database = mongo_client[
    settings.MONGODB_DATABASE
]