from __future__ import annotations
import asyncio
import os
import tempfile
import uuid
from pathlib import Path
from bot.config import config


class AudioConverter:
    """Converts any audio/video format to MP3 optimized for Whisper API."""
    
    @staticmethod
    async def convert_to_mp3(input_path: str) -> str:
        """Convert any audio/video file to MP3 (16kHz, mono, 64kbps).
        Returns path to the output MP3 file.
        """
        output_path = str(config.temp_dir / f"{uuid.uuid4().hex}.mp3")
        
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-i", input_path,
            "-vn",           # No video
            "-acodec", "libmp3lame",
            "-ar", "16000",  # 16kHz sample rate
            "-ac", "1",      # Mono
            "-b:a", "64k",   # 64kbps bitrate
            "-y",            # Overwrite
            output_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await process.wait()
        
        if process.returncode != 0:
            raise RuntimeError("FFmpeg konvertatsiya xatoligi")
        
        return output_path
    
    @staticmethod
    async def get_duration(file_path: str) -> int:
        """Get audio duration in seconds using ffprobe."""
        process = await asyncio.create_subprocess_exec(
            "ffprobe", "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            file_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await process.communicate()
        
        try:
            return int(float(stdout.decode().strip()))
        except (ValueError, AttributeError):
            return 0
    
    @staticmethod
    async def split_audio(file_path: str, max_size_mb: int = 24) -> list[str]:
        """Split large audio into chunks under max_size_mb.
        Uses ffmpeg segment for reliable splitting.
        """
        file_size = os.path.getsize(file_path)
        if file_size <= max_size_mb * 1024 * 1024:
            return [file_path]
        
        # Get duration
        duration = await AudioConverter.get_duration(file_path)
        if duration <= 0:
            return [file_path]
        
        # Calculate chunk duration to stay under size limit
        bytes_per_second = file_size / duration
        chunk_duration = int((max_size_mb * 1024 * 1024) / bytes_per_second)
        chunk_duration = max(60, chunk_duration)  # Minimum 1 minute
        
        output_pattern = str(config.temp_dir / f"{uuid.uuid4().hex}_chunk_%03d.mp3")
        
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-i", file_path,
            "-f", "segment",
            "-segment_time", str(chunk_duration),
            "-c:a", "libmp3lame",
            "-ar", "16000",
            "-ac", "1",
            "-b:a", "64k",
            "-y",
            output_pattern,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await process.wait()
        
        # Find all chunk files
        base_name = output_pattern.replace("%03d", "*")
        chunk_dir = config.temp_dir
        prefix = Path(output_pattern).stem.replace("%03d", "")
        
        chunks = sorted([
            str(f) for f in chunk_dir.glob(f"{prefix}*.mp3")
        ])
        
        return chunks if chunks else [file_path]
    
    @staticmethod
    def cleanup(file_path: str):
        """Remove temporary file."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass
