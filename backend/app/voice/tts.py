"""Text-to-Speech service (ElevenLabs) -- Phase 2 placeholder."""


class TTSService:
    """Placeholder for ElevenLabs TTS integration."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def synthesize(self, text: str, voice_id: str = "default") -> bytes:
        raise NotImplementedError("TTS will be implemented in Phase 2")

    async def stream_synthesize(self, text: str, voice_id: str = "default"):
        raise NotImplementedError("Streaming TTS will be implemented in Phase 2")
