# 🎙 Voice-to-Text Intelligent AI System

Professional darajadagi Telegram bot — har qanday audio/video fayllarni sun'iy intellekt (AI) yordamida yuqori aniqlikdagi matnga aylantiradi.

## ✨ Xususiyatlar

| Xususiyat | Tavsif |
|-----------|--------|
| 🎤 Ovozli xabarlar | Voice note'larni matnga aylantirish |
| 🎵 Audio fayllar | .mp3, .wav, .ogg, .m4a formatlarini qo'llab-quvvatlash |
| 🎬 Video fayllar | .mp4, .mov — videodan audio ajratib olish |
| ⭕ Dumaloq video | Telegram video note (круглик) |
| 🌐 Ko'p tilli | O'zbek, Русский, English (avtomatik aniqlash) |
| 📝 Matn eksport | Chatga to'g'ridan-to'g'ri yozib berish |
| 📄 PDF eksport | Professional korporativ hujjat yaratish |
| 💎 Premium tizim | Kunlik limit + Premium obuna |
| 📊 Admin panel | Statistika, broadcast, premium boshqaruvi |
| ⚡ Progress bar | Real-vaqtda qayta ishlash jarayonini ko'rsatish |

## 🛠 Texnologik Stack

- **Backend:** Python 3.10+ / Aiogram 3.x (Asinxron)
- **AI Transkripsiya:** Groq Whisper API (`whisper-large-v3-turbo`)
- **Post-Processing:** OpenAI GPT-4o (Tinish belgilari, xato to'g'rilash)
- **Audio konvertatsiya:** FFmpeg (Har qanday formatdan MP3 ga)
- **Database:** PostgreSQL + asyncpg
- **PDF generator:** ReportLab (Professional hujjatlar)

## 📋 Talablar

- Python 3.10+
- FFmpeg (tizimda o'rnatilgan bo'lishi kerak)
- PostgreSQL 14+

## 🚀 O'rnatish

### 1. Repozitoriyani klonlash

```bash
git clone <repository-url>
cd voise_bot
```

### 2. Virtual muhit yaratish

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. Kutubxonalarni o'rnatish

```bash
pip install -r requirements.txt
```

### 4. Sozlamalar

`.env.example` faylini `.env` ga nusxalab, qiymatlarini to'ldiring:

```bash
cp .env.example .env
```

```env
BOT_TOKEN=your_telegram_bot_token
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key
DATABASE_URL=postgresql://user:password@localhost:5432/voice_bot
ADMIN_IDS=123456789
DAILY_LIMIT_SECONDS=300
MAX_FILE_SIZE_MB=20
```

### 5. PostgreSQL bazasini yaratish

```sql
CREATE DATABASE voice_bot;
```

### 6. Shriftlarni yuklab olish

PDF generatsiya uchun DejaVuSans shriftlari kerak:

```bash
mkdir fonts
# DejaVuSans.ttf va DejaVuSans-Bold.ttf fayllarini fonts/ papkasiga joylashtiring
# https://dejavu-fonts.github.io/ dan yuklab olish mumkin
```

### 7. Botni ishga tushirish

```bash
python -m bot
```

## 📌 Buyruqlar

| Buyruq | Tavsif | Kim uchun |
|--------|--------|-----------|
| `/start` | Boshlash | Barcha |
| `/help` | Qo'llanma | Barcha |
| `/mystats` | Shaxsiy statistika | Barcha |
| `/stats` | Umumiy statistika | Admin |
| `/premium <user_id> [kun]` | Premium berish | Admin |
| `/broadcast <xabar>` | Hammaga xabar | Admin |

## 📁 Loyiha tuzilmasi

```
voise_bot/
├── .env                          # Sozlamalar
├── .env.example                  # Namuna
├── requirements.txt              # Kutubxonalar
├── README.md                     # Hujjat
├── fonts/                        # PDF shriftlari
│   ├── DejaVuSans.ttf
│   └── DejaVuSans-Bold.ttf
└── bot/
    ├── __init__.py
    ├── __main__.py               # Kirish nuqtasi
    ├── config.py                 # Sozlamalar
    ├── loader.py                 # Bot/Dispatcher
    ├── handlers/
    │   ├── start.py              # /start, /help, /mystats
    │   ├── media.py              # Media qayta ishlash
    │   ├── callback.py           # Inline tugmalar
    │   └── admin.py              # Admin buyruqlar
    ├── keyboards/
    │   └── inline.py             # Inline klaviaturalar
    ├── middlewares/
    │   ├── throttling.py         # Flood himoya
    │   └── database.py           # DB injection
    ├── services/
    │   ├── transcription.py      # Whisper + GPT-4o
    │   ├── audio_converter.py    # FFmpeg konvertatsiya
    │   └── pdf_generator.py      # PDF yaratish
    ├── database/
    │   ├── connection.py         # asyncpg pool
    │   └── queries.py            # SQL so'rovlar
    └── utils/
        ├── text_formatter.py     # Matn formatlash
        └── progress.py           # Progress bar
```

## ⚙️ Qayta ishlash jarayoni

```
Foydalanuvchi media yuboradi
    ↓
📥 Fayl yuklanadi (Telegram → Server)
    ↓
🔄 FFmpeg: Audio konvertatsiya (→ MP3 16kHz mono)
    ↓
🧠 Groq Whisper: Nutqni matnga aylantirish
    ↓
✨ GPT-4o: Matnni tahrirlash va tozalash
    ↓
📝 Matn yoki 📄 PDF formatida taqdim etish
```

## 📄 Litsenziya

MIT License
