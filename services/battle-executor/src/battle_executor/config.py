"""
Configuration management for battle executor service
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API server host")
    api_port: int = Field(default=8000, description="API server port")
    api_workers: int = Field(default=4, description="Number of API workers")
    log_level: str = Field(default="info", description="Logging level")

    # RabbitMQ Configuration
    rabbitmq_host: str = Field(default="localhost")
    rabbitmq_port: int = Field(default=5672)
    rabbitmq_user: str = Field(default="admin")
    rabbitmq_password: str = Field(default="admin")
    rabbitmq_vhost: str = Field(default="/")
    rabbitmq_url: Optional[str] = Field(default=None)

    # Redis Configuration
    redis_host: str = Field(default="localhost")
    redis_port: int = Field(default=6379)
    redis_db: int = Field(default=0)
    redis_password: Optional[str] = Field(default=None)
    redis_url: Optional[str] = Field(default=None)

    # PostgreSQL Configuration
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432)
    postgres_db: str = Field(default="battle_executor")
    postgres_user: str = Field(default="postgres")
    postgres_password: str = Field(default="postgres")
    database_url: Optional[str] = Field(default=None)

    # Celery Configuration
    celery_broker_url: Optional[str] = Field(default=None)
    celery_result_backend: Optional[str] = Field(default=None)
    celery_worker_concurrency: int = Field(default=4)
    celery_task_time_limit: int = Field(default=300)
    celery_task_soft_time_limit: int = Field(default=270)

    # Battle Configuration
    max_battle_turns: int = Field(default=1000, description="Maximum turns per battle")
    max_code_length: int = Field(default=5000, description="Max Lua code length")
    max_memory_size: int = Field(default=1024, description="Max player memory (bytes)")
    execution_timeout_ms: int = Field(default=100, description="Lua execution timeout (ms)")

    # Security
    secret_key: str = Field(default="dev-secret-key-change-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)

    # Development
    debug: bool = Field(default=False)
    testing: bool = Field(default=False)

    def get_rabbitmq_url(self) -> str:
        """Get RabbitMQ connection URL"""
        if self.rabbitmq_url:
            return self.rabbitmq_url
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}{self.rabbitmq_vhost}"
        )

    def get_redis_url(self) -> str:
        """Get Redis connection URL"""
        if self.redis_url:
            return self.redis_url
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{password_part}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    def get_database_url(self) -> str:
        """Get PostgreSQL connection URL"""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    def get_celery_broker_url(self) -> str:
        """Get Celery broker URL (RabbitMQ)"""
        return self.celery_broker_url or self.get_rabbitmq_url()

    def get_celery_result_backend(self) -> str:
        """Get Celery result backend URL (Redis)"""
        return self.celery_result_backend or self.get_redis_url()


# Global settings instance
settings = Settings()
