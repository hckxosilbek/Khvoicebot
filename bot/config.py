import os
from dataclasses import dataclass, field
from dotenv import load_dotenv
from pathlib import Path

# .env faylidagi oʻzgaruvchilarni tizimga yuklash
load_dotenv()

# Terminalda kalit o'qildimi yoki yo'qmi, srazu tekshiramiz
print("\n" + "="*40)
print("TEKSHIRUV - GROQ KALIT:", os.getenv("GROQ_API_KEY"))
print("="*40 + "\n")
@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    database_url: str = "sqlite+aiosqlite:///voice_bot.db"
    admin_ids: list = field(default_factory=lambda: [721512859])
    daily_limit_seconds: int = int(os.getenv("DAILY_LIMIT_SECONDS", "300"))
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "20"))

    # Papka yoʻllari (Paths)
    base_dir: Path = Path(__file__).resolve().parent.parent
    fonts_dir: Path = base_dir / "fonts"
    temp_dir: Path = base_dir / "temp"

# Sozlamalarni bitta obyekt qilib eksport qilish
config = Config()