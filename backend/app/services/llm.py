"""LLM client abstraction supporting OpenAI and Anthropic."""

import json

from openai import AsyncOpenAI


class LLMService:
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        json_mode: bool = False,
    ) -> str:
        """Generate a response from the LLM."""
        kwargs: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self.client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    async def generate_with_history(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> str:
        """Generate with full conversation history."""
        all_messages = [{"role": "system", "content": system_prompt}] + messages
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=all_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    async def extract_topics(self, text: str) -> list[str]:
        """Extract topic tags from a text."""
        response = await self.generate(
            system_prompt=(
                "Extract 1-5 topic tags from the following text. "
                'Return as a JSON object with a "topics" key containing an array of strings. '
                'Example: {"topics": ["weather", "water cycle"]}'
            ),
            user_message=text,
            temperature=0.0,
            max_tokens=100,
            json_mode=True,
        )
        try:
            data = json.loads(response)
            if isinstance(data, dict) and "topics" in data:
                return data["topics"]
            if isinstance(data, list):
                return data
            return list(data.values())[0] if data else []
        except (json.JSONDecodeError, IndexError, KeyError):
            return []
