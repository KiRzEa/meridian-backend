from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):

    # Database — Cosmos DB for MongoDB, vCore free tier.
    # Same reasoning as the sibling repos: the RU-based Mongo API breaks
    # under this kind of write pattern; vCore is the tested flavor.
    MONGODB_CONNECTION_STRING: str
    MONGODB_DATABASE: str

    # Stripe — test mode only. Used exclusively by scripts/seed.py to
    # create real PaymentIntents for refundable fixture orders. The API
    # itself never calls Stripe — that's the consuming agent's job.
    STRIPE_TEST_SECRET_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
