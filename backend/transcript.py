import logging
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
from urllib.parse import urlparse, parse_qs
import re
from pydantic import BaseModel, HttpUrl, field_validator
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO) # level logging info olmasi mesajlarin onem sirasini belirler 1-debug 2-info 3-warning 4-error 5-critical
# info olarak belirledigimib icin debuglar gormezden gelincek 
logger = logging.getLogger(__name__) #name burda trancript.py oldugu icin bu dosya doncek


# 1. Adım: Karmaşık Regex Deseni (Shorts dahil her şeyi yakalar)
YOUTUBE_REGEX = r'(?:https?://)?(?:www\.)?(?:youtube\.com/(?:[^/]+/.+/|(?:v|e(?:mbed)?|shorts)/|.*[?&]v=)|youtu\.be/)([^"&?/\s]{11})'

# 2. Adım: Pydantic Modeli (API'ye gelecek isteği tanımlar)
class YouTubeRequest(BaseModel):
    url: str  # Önce str olarak alalım, sonra doğrulayalım

    @field_validator('url')
    @classmethod
    def validate_youtube_url(cls, v):
        # Baştaki ve sondaki boşlukları temizleyelim
        v = v.strip()
        # Regex ile kontrol edelim
        if not re.search(YOUTUBE_REGEX, v):
            raise ValueError('Geçerli bir YouTube URL\'si girmelisiniz (Shorts dahil).')
        return v

# 3. Adım: Temizlenmiş fonksiyon
def extract_video_id(url: str) -> str | None:
    match = re.search(YOUTUBE_REGEX, url)
    if match:
        return match.group(1)
    return None

@dataclass(slots=True)
class TranscriptResult:
    success: bool
    video_id: str | None
    transcript: str | None
    language: str | None
    word_count: int | None = None
    duration_seconds: float | None = None
    error: str | None = None

def get_transcript(url: str) -> TranscriptResult:
    video_id = extract_video_id(url)
    
    if not video_id:
        return TranscriptResult(
            success=False, 
            video_id=None, 
            transcript=None, 
            language=None, 
            error="Geçersiz YouTube URL'i"
        )

    try:
        ytt = YouTubeTranscriptApi()  # ← bu satırı ekle
        
        try:
            fetched = ytt.fetch(video_id, languages=["tr", "en"])
            language = "tr/en"
        except NoTranscriptFound:
            transcript_list = ytt.list(video_id)
            first = next(iter(transcript_list))
            fetched = first.fetch()
            language = first.language_code

        full_text = " ".join([entry.text for entry in fetched])
        # Kelime sayısını ve süreyi (saniye cinsinden) hesapla
        word_count = len(full_text.split())
        
        # Son cümlenin başladığı süre + süresi bize toplam videonun yaklaşık uzunluğunu verir
        duration_sec = 0.0
        if fetched and isinstance(fetched, list):
            last_entry = fetched[-1]
            if isinstance(last_entry, dict) and 'start' in last_entry and 'duration' in last_entry:
                duration_sec = last_entry['start'] + last_entry['duration']
            elif hasattr(last_entry, 'start') and hasattr(last_entry, 'duration'):
                duration_sec = last_entry.start + last_entry.duration

        if word_count < 50:
            return TranscriptResult(
                success=False, 
                video_id=video_id, 
                transcript=None, 
                language=None, 
                error="İçerik çok kısa, analiz için yetersiz."
            )

        logger.info(f"Transcript başarıyla çekildi: {video_id} ({language}) - Kelime: {word_count}, Süre: {duration_sec:.1f}sn")
        
        return TranscriptResult(
            success=True, 
            video_id=video_id, 
            transcript=full_text, 
            language=language,
            word_count=word_count,
            duration_seconds=duration_sec
        )

    except (TranscriptsDisabled, NoTranscriptFound) as e:
        logger.warning(f"Transcript bulunamadı veya kapalı: {video_id}")
        return TranscriptResult(
            success=False, 
            video_id=video_id, 
            transcript=None, 
            language=None, 
            error="Bu video için altyazı desteği bulunmuyor."
        )
    except Exception as e:
        logger.error(f"Transcript çekilirken beklenmeyen hata: {e}")
        return TranscriptResult(
            success=False, 
            video_id=video_id, 
            transcript=None, 
            language=None, 
            error=f"Beklenmeyen bir hata oluştu: {str(e)}"
        )
        
def get_video_title(video_id: str) -> str | None:
    try:
        import requests
        import re
        url = f"https://www.youtube.com/watch?v={video_id}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers)
        match = re.search(r'<title>(.+?) - YouTube</title>', response.text)
        if match:
            return match.group(1)
        return None
    except Exception as e:
        logger.error(f"Title çekilemedi: {e}")
        return None