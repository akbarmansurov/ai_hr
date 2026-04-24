from typing import Any

from loggers import get_logger
from src.core.ai.interfaces import BaseAIClient
from src.main.config import config

logger = get_logger(__name__)


class AIService:
    def __init__(self, client: BaseAIClient) -> None:
        self.client = client

    async def generate_text(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        temperature = temperature or config.ai.DEFAULT_TEMPERATURE
        max_tokens = max_tokens or config.ai.DEFAULT_MAX_TOKENS

        return await self.client.generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any],
        *,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Any:
        temperature = temperature or config.ai.DEFAULT_TEMPERATURE
        max_tokens = max_tokens or config.ai.DEFAULT_MAX_TOKENS

        return await self.client.generate_json(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            schema=schema,
        )
