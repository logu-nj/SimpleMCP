from __future__ import annotations

from langchain_aws import ChatBedrockConverse

from .config import settings


def build_llm(*, temperature: float | None = None) -> ChatBedrockConverse:
    """Bedrock Converse chat model. Requires the target model to support tool-use
    via the Converse API, since domain agents call MCP tools through bind_tools().
    """
    return ChatBedrockConverse(
        model=settings.bedrock_model_id,
        region_name=settings.aws_region,
        temperature=settings.bedrock_temperature if temperature is None else temperature,
    )
