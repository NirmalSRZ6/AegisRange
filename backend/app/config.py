from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.agent_store import AgentConfig
from app.shield import ShieldConfig
from app.synthetic import Limits

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", extra="ignore", hide_input_in_errors=True
    )
    shield: ShieldConfig | None = Field(default=None, repr=False)
    event_retention: int = Field(default=25000, ge=1000, le=100000)
    ollama_enabled: bool = True
    agent: AgentConfig = Field(default_factory=AgentConfig)
    sim_limits: Limits = Field(default_factory=Limits)
    app_name: str = Field(default="AegisRange", min_length=1, max_length=60)
    app_env: Literal["development", "test", "production"] = "development"
    backend_host: Literal["127.0.0.1"] = "127.0.0.1"
    backend_port: int = Field(default=8000, ge=1024, le=65535)
    frontend_origin: str = Field(
        default="http://127.0.0.1:5173",
        pattern=r"^http://(127\.0\.0\.1|localhost):[1-9][0-9]{3,4}$",
    )
    database_path: Path = Path("data/aegis.sqlite")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("frontend_origin")
    @classmethod
    def local_port(cls, value: str) -> str:
        if not 1024 <= int(value.rsplit(":", 1)[1]) <= 65535:
            raise ValueError("Invalid frontend port")
        return value

    @property
    def database(self) -> Path:
        return ROOT / self.database_path
