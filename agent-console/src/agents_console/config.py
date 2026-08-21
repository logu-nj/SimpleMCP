from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, loaded from the environment / .env file.

    LangSmith tracing (LANGCHAIN_TRACING_V2 / LANGCHAIN_API_KEY / LANGCHAIN_PROJECT)
    is intentionally not modeled here - langchain reads those directly from the
    process environment, so .env.example documents them but main.py just loads
    the .env file and lets langchain pick them up.
    """

    aws_region: str = "us-east-1"
    bedrock_model_id: str = "openai.gpt-oss-120b-1:0"
    bedrock_temperature: float = 0.1

    mcp_server_url: str = "http://localhost:5100/mcp/v1"
    mcp_transport: str = "streamable_http"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
