import os
import uuid
import yt_dlp
from typing import Dict, Optional

class VideoDownloader:
    """Instagram, YouTube, TikTok va Facebook'dan video/audio yuklash xizmati."""
    
    # cookies.txt faylining aniq absolyut manzilini hisoblash
    # (Bu loyihaning bosh papkasida turgan cookies.txt faylini qidiradi)
    COOKIES_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "cookies.txt"))
    
    @classmethod
    def get_info(cls, url: str) -> Optional[Dict]:
        """Link haqida ma'lumot olish (Tekshirish uchun)."""
        ydl_opts = {
            'noplaylist': True, 
            'quiet': True,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            }
        }
        
        # Agar cookies fayli mavjud bo'lsa, uni sozlamalarga qo'shish
        if os.path.exists(cls.COOKIES_PATH):
            ydl_opts['cookiefile'] = cls.COOKIES_PATH
            
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info
        except Exception:
            return None

    @classmethod
    async def download_media(cls, url: str, download_type: str = "video") -> Optional[str]:
        """Video yoki Audioni yuklab olish va fayl yo'lini (path) qaytarish."""
        os.makedirs("temp", exist_ok=True)
        unique_id = uuid.uuid4().hex[:10]
        
        base_opts = {
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
                'Referer': 'https://www.instagram.com/',
            }
        }
        
        # Cookie faylini tekshirish va ulash
        if os.path.exists(cls.COOKIES_PATH):
            base_opts['cookiefile'] = cls.COOKIES_PATH
            print(f"[INFO] Cookie fayli topildi va yuklashga ulandi: {cls.COOKIES_PATH}")
        else:
            print(f"[WARNING] Diqqat! Cookie fayli topilmadi: {cls.COOKIES_PATH}")
        
        if download_type == "audio":
            base_opts.update({
                'format': 'bestaudio/best',
                'outtmpl': f"temp/dl_{unique_id}.%(ext)s",
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            })
        else:
            base_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                'outtmpl': f"temp/dl_{unique_id}.mp4",
                'merge_output_format': 'mp4',
            })

        try:
            with yt_dlp.YoutubeDL(base_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                if download_type == "audio":
                    file_path = f"temp/dl_{unique_id}.mp3"
                else:
                    file_path = f"temp/dl_{unique_id}.mp4"
                    if not os.path.exists(file_path):
                        file_path = ydl.prepare_filename(info)
                
                if os.path.exists(file_path):
                    return file_path
            return None
        except Exception as e:
            print(f"Yuklashda xatolik yuz berdi: {str(e)}")
            return None