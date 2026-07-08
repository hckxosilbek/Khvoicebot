from __future__ import annotations
"""Two-stage transcription service: Groq Whisper only (OpenAI bypassed)."""

import os
from groq import AsyncGroq
from bot.config import config


class TranscriptionService:
    """Transcription pipeline using Groq Whisper only."""

    def __init__(self):
        self.groq_client = AsyncGroq(api_key=config.groq_api_key)

    async def transcribe(self, audio_path: str, language: str = None) -> str:
        """Transcribe audio using Groq Whisper API.

        Args:
            audio_path: Path to the audio file (MP3)
            language: ISO-639-1 code ('uz', 'ru', 'en') or None for auto-detect

        Returns:
            Raw transcribed text
        """
        with open(audio_path, "rb") as audio_file:
            kwargs = {
                "file": (os.path.basename(audio_path), audio_file.read()),
                "model": "whisper-large-v3-turbo",
                "response_format": "text",
            }
            if language:
                kwargs["language"] = language

            transcription = await self.groq_client.audio.transcriptions.create(
                **kwargs
            )

        if isinstance(transcription, str):
            return transcription.strip()
        return transcription.text.strip()

    async def transcribe_chunks(
        self, chunk_paths: list[str], language: str = None
    ) -> str:
        """Transcribe multiple audio chunks and join results."""
        results = []
        for chunk_path in chunk_paths:
            text = await self.transcribe(chunk_path, language)
            if text:
                results.append(text)
        return " ".join(results)

    async def post_process(self, raw_text: str) -> str:
        """Bypassed OpenAI post-processing and returns raw text directly."""
        return raw_text

    async def full_pipeline(
        self, audio_path: str, language: str = None
    ) -> tuple[str, str]:
        """Run full transcription pipeline using only Groq.

        Returns:
            Tuple of (raw_text, processed_text)
        """
        raw_text = await self.transcribe(audio_path, language)

        if not raw_text:
            return "", ""

        # OpenAI o'rniga to'g'ridan-to'g'ri matnning o'zini qaytaramiz
        return raw_text, raw_text


# Singleton instance
transcription_service = TranscriptionService()