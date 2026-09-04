from __future__ import annotations
"""Two-stage transcription service with dynamic single-language AI translator."""

import os
from groq import AsyncGroq
from bot.config import config


class TranscriptionService:
    """Transcription pipeline using Groq Whisper and Llama-3 Inline Translator."""

    def __init__(self):
        self.groq_client = AsyncGroq(api_key=config.groq_api_key)

    async def transcribe(self, audio_path: str, language: str = None) -> str:
        """Audio faylni Groq Whisper API orqali matnga o'girish."""
        if not os.path.exists(audio_path):
            return ""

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
        """10 daqiqa+ uzunlikdagi audiolarning har bir bo'lagini o'girish va birlashtirish."""
        results = []
        for chunk_path in chunk_paths:
            text = await self.transcribe(chunk_path, language)
            if text:
                results.append(text)
        return " ".join(results)

    async def post_process(self, raw_text: str, target_language: str) -> str:
        """Matnni foydalanuvchi tanlagan aniq bir tilga Groq Llama-3 modeli yordamida o'girish."""
        if not raw_text.strip():
            return "Matn bo'sh."

        try:
            system_prompt = (
                f"Siz professional tarjimonsiz. Berilgan matnni faqat va faqat {target_language}ga "
                "juda aniq va tushunarli qilib tarjima qilib bering. "
                "Faqat tayyor tarjima matnini qaytaring, ortiqcha gap yoki 'Mana tarjima' deb yozmang."
            )

            chat_completion = await self.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": raw_text}
                ],
                model="openai/gpt-oss-120b",
                temperature=0.3,
            )
            return chat_completion.choices[0].message.content.strip()
        except Exception as e:
            return f"⚠️ Tarjima qilishda xatolik yuz berdi: {str(e)}"

    async def full_pipeline(
        self, audio_path: str, language: str = None, chunk_paths: list[str] = None
    ) -> tuple[str, str]:
        """Eski logikalar bilan moslik (compatibility) uchun pipeline qismi.
        
        Ushbu metod transkripsiyadan so'ng asl matnni qaytaradi.
        """
        if chunk_paths:
            raw_text = await self.transcribe_chunks(chunk_paths, language)
        else:
            raw_text = await self.transcribe(audio_path, language)

        return raw_text, raw_text


# Singleton instance
transcription_service = TranscriptionService()