import json
import time
from typing import Any

from google import genai
from google.api_core.exceptions import GoogleAPIError
from google.genai.errors import ClientError, ServerError

from loggers import get_logger
from src.core.ai.interfaces import BaseAIClient
from src.core.errors.exceptions import InfrastructureException
from src.core.patterns.singleton import singleton
from src.main.config import config

logger = get_logger(__name__)


@singleton
class GeminiClient(BaseAIClient):
    def __init__(self) -> None:
        self.client = genai.Client(api_key=config.ai.GEMINI_API_KEY)
        self.model = config.ai.GEMINI_MODEL

        self._sessions: dict[str, Any] = {}

    async def generate_text(
        self,
        prompt: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        system_prompt: str | None = None,
    ) -> str:
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=temperature, max_output_tokens=max_tokens
                ),
            )
            text = response.text
            if not text:
                raise InfrastructureException("AI returned empty response.")
            return str(text)

        except (GoogleAPIError, ServerError, ClientError) as e:
            raise InfrastructureException("AI provider error.") from e

    async def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        system_prompt: str | None = None,
    ) -> Any:
        schema_prompt = (
            "Return ONLY valid JSON matching this schema:\n" f"{schema}\n\n{prompt}"
        )

        full_prompt = schema_prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{schema_prompt}"

        prompt_tokens_estimate = len(full_prompt) // 4

        logger.debug(
            "[AI] Sending request to Gemini | model=%s prompt_chars=%s prompt_tokens_est=%s max_tokens=%s",
            self.model,
            len(full_prompt),
            prompt_tokens_estimate,
            max_tokens,
        )
        start = time.perf_counter()

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                ),
            )
            duration = time.perf_counter() - start

            logger.info(
                "[AI] Gemini response received | model=%s duration=%.3fs",
                self.model,
                duration,
            )
            text = response.text
            if not text:
                raise InfrastructureException("AI returned empty response")

            try:
                return json.loads(text)

            except json.JSONDecodeError as e:
                logger.error("AI returned invalid JSON")
                raise InfrastructureException("Invalid JSON from AI") from e

        except (GoogleAPIError, ServerError, ClientError) as e:

            raise InfrastructureException("AI provider error.") from e
