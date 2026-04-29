from abc import ABC, abstractmethod


class AIProvider(ABC):
    @abstractmethod
    def analyze(self, payload: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def generate_ad(self, prompt: str) -> dict:
        raise NotImplementedError

