import os
import logging
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from models import Base

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


load_dotenv()
logger=logging.getLogger(__name__)

# Format: sürücü://kullanıcı:şifre@host:port/veritabanı_adı
DATABASE_URL = (
    f"postgresql+asyncpg://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=True,           # Terminalde SQL komutlarını görmek için (geliştirme aşamasında açık kalsın)
    pool_size=10,        # Bellek tasarrufu için aynı anda 10 bağlantı
    max_overflow=20,     # Yoğun anlarda ek kapasite
    pool_pre_ping=True   # Her sorguda "bağlantı hala açık mı?" diye kontrol eder
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False # Bellek ve hız için nesneleri hemen "öldürmez"
)

async def init_db():
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Tablolar başarıyla oluşturuldu veya zaten mevcuttu.")
        
    except Exception as e:
        logger.error(f"Tablo oluşturma sırasında kritik hata: {e}")
        raise
    
@asynccontextmanager
async def get_db() -> AsyncSession:
    """veritabani oturumu acar ve is bitince otomatik kapatir"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"DB hatasi: {e}")
            raise
        finally:
            await session.close()

    
