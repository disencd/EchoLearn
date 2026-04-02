"""Speech-to-Text service (Whisper) -- Phase 2 placeholder."""


class STTService:
    """Placeholder for OpenAI Whisper STT integration."""

    def __init__(self, api_key: str, model: str = "whisper-1"):
        self.api_key = api_key
        self.model = model

    async def transcribe(self, audio_data: bytes, language: str = "en") -> str:
        raise NotImplementedError("STT will be implemented in Phase 2")
