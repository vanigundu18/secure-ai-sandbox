"""Explicit, fail-closed runtime configuration."""
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    mode: Literal["demo", "vertex"] = "demo"
    gateway_api_key: SecretStr = SecretStr("")
    gcp_project: str = ""
    gcp_location: str = "us-central1"
    vertex_model: str = ""
    max_output_tokens: int = Field(512, ge=1, le=2048)
    max_prompt_length: int = Field(4000, ge=1, le=32000)
    rate_limit_per_minute: int = Field(30, ge=1, le=600)
    max_concurrent: int = Field(4, ge=1, le=32)
    @model_validator(mode="after")
    def validate_live(self):
        if self.mode == "vertex" and (
            len(self.gateway_api_key.get_secret_value()) < 32
            or not self.gcp_project or not self.vertex_model
        ):
            raise ValueError("Vertex mode requires GCP_PROJECT, VERTEX_MODEL and a 32+ character GATEWAY_API_KEY")
        return self

settings = Settings()
