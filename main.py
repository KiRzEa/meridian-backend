from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.v1.health.router import router as health_router
from src.core.logging import setup_logger

logger = setup_logger(__name__)

app = FastAPI(
    title="meridian-backend",
    description="Core CRUD backend for Meridian Supply — customers, products, orders, payments.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten before any public deploy
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")

# NOT YET IMPLEMENTED — planned via speckit, see README §"Entities" and §"API":
#   - src/models/{customer,product,order,payment}.py
#   - src/repositories/{customer,product,order,payment}_repository.py
#   - src/api/v1/{customers,products,orders}/router.py
#   - scripts/seed.py   (Faker fixtures + real Stripe test PaymentIntents)
