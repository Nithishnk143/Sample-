# llama_client.py
import requests
import json

class OllamaClient:
    def __init__(self, model: str, host: str = "http://localhost:11434"):
        self.model = model
        self.base = host

    def generate(self, system: str, prompt: str, temperature: float = 0.6):
        url = f"{self.base}/api/generate"
        body = {
            "model": self.model,
            "system": system,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature}
        }
        r = requests.post(url, json=body, timeout=120)
        r.raise_for_status()
        data = r.json()
        return data.get("response", "").strip()
