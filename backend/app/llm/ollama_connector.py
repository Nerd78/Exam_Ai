"""Ollama LLM connector for paper generation, evaluation, and chat."""

import requests
import json
from typing import Optional, List
from dataclasses import dataclass


@dataclass
class OllamaConfig:
    base_url: str = "http://127.0.0.1:11434"
    model_name: str = "phi"
    temperature: float = 0.7
    top_p: float = 0.9
    timeout: int = 300


class OllamaConnector:
    def __init__(self, config: Optional[OllamaConfig] = None):
        self.config = config or OllamaConfig()
        self.base_url = self.config.base_url
        self.model_name = self.config.model_name
        self._verify_connection()

    # --------------------------------------------------
    # CONNECTION CHECK
    # --------------------------------------------------

    def _verify_connection(self) -> bool:
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            response.raise_for_status()
            print(f"✓ Connected to Ollama at {self.base_url}")
            return True
        except requests.RequestException:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: ollama serve"
            )

    # --------------------------------------------------
    # GENERATE (Single Prompt)
    # --------------------------------------------------

    def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
    ) -> str:

        temp = temperature if temperature is not None else self.config.temperature

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "options": {
                "temperature": temp,
                "top_p": self.config.top_p,
            },
            "stream": False
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.config.timeout,
            )

            response.raise_for_status()
            result = response.json()

            return result["message"]["content"].strip()

        except requests.RequestException as e:
            raise RuntimeError(f"Ollama request failed: {str(e)}")

    # --------------------------------------------------
    # CHAT (Conversation Mode)
    # --------------------------------------------------

    def chat(
        self,
        messages: List[dict],
        temperature: Optional[float] = None,
    ) -> str:

        temp = temperature if temperature is not None else self.config.temperature

        payload = {
            "model": self.model_name,
            "messages": messages,
            "options": {
                "temperature": temp,
                "top_p": self.config.top_p,
            },
            "stream": False
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.config.timeout,
            )

            response.raise_for_status()
            result = response.json()

            return result["message"]["content"].strip()

        except requests.RequestException as e:
            raise RuntimeError(f"Ollama chat request failed: {str(e)}")

    # --------------------------------------------------
    # LIST MODELS
    # --------------------------------------------------

    def list_models(self) -> List[str]:
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
        except requests.RequestException as e:
            print(f"Error listing models: {str(e)}")
            return []

    # --------------------------------------------------
    # SWITCH MODEL
    # --------------------------------------------------

    def set_model(self, model_name: str):
        self.model_name = model_name
        print(f"Switched to model: {model_name}")