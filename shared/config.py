import os
from dataclasses import dataclass


@dataclass
class DatabaseConfig:
    host: str = os.getenv("DB_HOST", "postgres")
    port: int = int(os.getenv("DB_PORT", "5432"))
    user: str = os.getenv("DB_USER", "medrelay")
    password: str = os.getenv("DB_PASSWORD", "medrelay_secret")
    name: str = os.getenv("DB_NAME", "medrelay")

    @property
    def url(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

    @property
    def sync_url(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


@dataclass
class RedisConfig:
    host: str = os.getenv("REDIS_HOST", "redis")
    port: int = int(os.getenv("REDIS_PORT", "6379"))

    @property
    def url(self) -> str:
        return f"redis://{self.host}:{self.port}/0"


@dataclass
class ServicePorts:
    gateway: int = 8000
    patient_records: int = 50051
    appointments: int = 50052
    lab_results: int = 50053
    billing: int = 50054


db_config = DatabaseConfig()
redis_config = RedisConfig()
service_ports = ServicePorts()
