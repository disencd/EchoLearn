"""Voice Activity Detection -- Phase 2 placeholder."""


class VADService:
    """Placeholder for Voice Activity Detection."""

    def __init__(self, threshold: float = 0.5, silence_duration_ms: int = 1500):
        self.threshold = threshold
        self.silence_duration_ms = silence_duration_ms

    def detect_speech(self, audio_chunk: bytes) -> bool:
        raise NotImplementedError("VAD will be implemented in Phase 2")
