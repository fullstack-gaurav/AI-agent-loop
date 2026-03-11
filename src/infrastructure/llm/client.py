from typing import Any, Dict, Optional
from openai import OpenAI
from config.config import MODEL_TYPE_MAPPER
import logging
import os


logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self, 
                 timeout: float = 30.0, 
                 max_retries: int = 1,
                 temperature: float = 0.5):
        
        self.timeout = timeout
        self.max_retries = max_retries
        self.temperature = temperature

    def _get_client(self, model_type: str):
        api_key = MODEL_TYPE_MAPPER.get(model_type, "GPT")
        if not api_key or not api_key.strip():
            raise ValueError(f"No API key configured for model type {model_type!r}")
        
        client = OpenAI(api_key = api_key, 
                        timeout = self.timeout, 
                        max_retries = self.max_retries)
        return client


    def run_model(self,
                  prompt: str | list[dict[str, Any]],
                  system_instruction: str = "You are a helpful customer support assistant",
                  *,
                  model_type: str = "GPT",
                  model_version: str = "gpt-5-mini",
                  tools: list[dict[str, Any]] | None = None,
                  previous_response_id: str | None = None) -> Any:

        request: dict[str, Any] = {
            "model": model_version,
            "instructions": system_instruction,
            "input": prompt,
        }

        if tools:
            request["tools"] = tools
        if previous_response_id:
            request["previous_response_id"] = previous_response_id

        client = self._get_client(model_type)
        if not model_version.startswith("gpt-5"):
            request["temperature"] = self.temperature
        response = client.responses.create(**request, timeout=self.timeout)
        return response


# if __name__ == "__main__":
#     llm_model = LLMClient()
#     response = llm_model.run_model("What is today's date?")
#     print(response)
