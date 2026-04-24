from src.core.ai.clients.gemini import GeminiClient
from src.core.ai.interfaces import BaseAIClient
from src.core.errors.exceptions import InfrastructureException


class AIClientFactory:

    _clients = {"gemini": GeminiClient}

    @classmethod
    def create(cls, name: str) -> BaseAIClient:
        client_class = cls._clients.get(name.lower())
        if not client_class:
            raise InfrastructureException(f"Unsupported client: {name}")
        return client_class()
