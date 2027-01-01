from pydantic import field_validator
from pydantic_settings import BaseSettings
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GROQ_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    AWS_ENDPOINT_URL_S3: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "ap-southeast-1"
    STORAGE_BUCKET: str = "hr-feedback"

    RESEND_API_KEY: str = ""
    FROM_EMAIL: str = "noreply@yourdomain.com"
    FRONTEND_URL: str = "http://localhost:5173"
    IS_PRODUCTION: bool = False
    # comma-separated extra origins, e.g. "https://hrfeedbacksystem.vercel.app,https://www.hrfeedbacksystem.vercel.app"
    EXTRA_CORS_ORIGINS: str = ""

    @field_validator("DATABASE_URL")
    @classmethod
    def for_asyncpg(cls, value: str) -> str:
        """Accepts the connection string exactly as Neon shows it."""
        url = make_url(value.strip()).set(drivername="postgresql+asyncpg")
        query = dict(url.query)
        query.pop("channel_binding", None)
        if "sslmode" in query:
            query["ssl"] = query.pop("sslmode")
        host = url.host
        if host and host.endswith(".neon.tech"):
            # The app keeps its own pool, and migrations need a direct connection
            host = host.replace("-pooler.", ".", 1)
        return url.set(host=host, query=query).render_as_string(hide_password=False)

    class Config:
        env_file = ".env"


settings = Settings()
