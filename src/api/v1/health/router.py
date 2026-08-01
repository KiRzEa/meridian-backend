from fastapi import APIRouter

from src.infrastructure.database.mongo.client import mongo_client

router = APIRouter(
    prefix="/health",
    tags=["Health"]
)


@router.get("")
async def health_check():
    try:
        mongo_client.admin.command("ping")
        db_status = "ok"
    except Exception:
        db_status = "error"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "mongodb": db_status,
    }
