from ai.providers.base import AIProvider


class MockAIProvider(AIProvider):
    def analyze(self, payload: dict) -> dict:
        return {"ok": True, "insights": payload}

    def generate_ad(self, prompt: str) -> dict:
        return {"text": "Короткая реклама на 5 секунд", "prompt": prompt}

