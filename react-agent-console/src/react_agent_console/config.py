from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, loaded from the environment / .env file.

    Langfuse tracing (LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST)
    is intentionally not modeled here - the langfuse SDK reads those directly
    from the process environment (see observability.py), so .env.example
    documents them but main.py just loads the .env file and lets langfuse pick
    them up.
    """

    aws_region: str = "us-east-1"
    bedrock_model_id: str = "openai.gpt-oss-120b-1:0"
    bedrock_temperature: float = 0.1

    mcp_server_url: str = "http://localhost:5100/mcp/v1"
    mcp_transport: str = "streamable_http"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
