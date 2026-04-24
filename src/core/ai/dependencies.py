from fastapi import Depends

from src.core.ai.factory import AIClientFactory
from src.core.ai.interfaces import BaseAIClient
from src.core.ai.service import AIService
from src.main.config import config


def get_ai_client() -> BaseAIClient:
    provider = config.ai.AI_PROVIDER
    return AIClientFactory.create(provider)


def get_ai_service(
    client: BaseAIClient = Depends(get_ai_client),
) -> AIService:
    return AIService(client=client)
