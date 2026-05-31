import os
import secrets
import logging
from datetime import datetime, timezone, timedelta
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import RefreshToken, User

logger= logging.getLogger(__name__)

JWT_SECRET=os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

if not JWT_SECRET:
    raise ValueError("JWT_SECRET .env dosyasında tanımlı olmalı")

# -------------------- JWT ACCESS TOKEN --------------------

def create_access_token(user_id: int, email:str) ->str:
    """"""
    """JWT access token uretir. 15 dk gecerli olmak uzere"""
    
    now=datetime.now(timezone.utc)
    expire= now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload= {
        "sub": str(user_id),       # subject = kullanıcı ID
        "email": email, 
        "iat": int(now.timestamp()), # issued at
        "exp": int(expire.timestamp()), # expires at
        "type": "access"
    }
    
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token


def verify_access_token(token: str) -> dict | None:
    """
    JWT access tokeni dogrular 
    gecerliyse payload doner degilse none
    """
    
    try:
        payload= jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])

        if payload.get("type")!= "access":
            logger.warning("token type 'access' degil")
            return None
        return payload
    
    except Exception as e:
        logger.warning(f"JWT dogrulama hatasi :{e}")
        return None

# -------------------- OPAK REFRESH TOKEN --------------------

def generate_refresh_token() ->str:
    """
    Kriptogragik olarak guvenli rastgele bir opak string uretir.
    Örnek: '8f3a9c2b...d4e7' (43 karakter)
    """
    return secrets.token_urlsafe(32)

async def save_refresh_token(db: AsyncSession, user_id: int, token: str) -> RefreshToken:
    """
    refresh tokeni db ye kaydeder
    """
    expires_at= datetime.now(timezone.utc) +    timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    
    refresh_token=RefreshToken(
        user_id=user_id,
        token=token,
        expires_at=expires_at,
        is_revoked=False
    )
    
    db.add(refresh_token)
    
    await db.commit()
    await db.refresh(refresh_token)
    
    logger.info(f"refresh token kaydedildi: user_id={user_id}")
    return refresh_token

async def verify_refresh_token(db: AsyncSession, token: str) -> RefreshToken | None:
    """
    Refresh tokeni dbden kontrol eder.
    token db de var mi
    revoke edilmis mi
    suresi gecmis mi
    hepsi gecerse refreshtoken objesini doner
    """
    
    result= await db.execute(
        select(RefreshToken).where(RefreshToken.token==token)
    )
    
    refresh_token= result.scalar_one_or_none()
    
    if not refresh_token:
        logger.warning("refresh token db de bulunamadi")
        return None

    if refresh_token.is_revoked:
        logger.warning(f"Refresh token revoke edilmiş: id={refresh_token.id}")
        return None
    
    if refresh_token.expires_at < datetime.now(timezone.utc):
        logger.warning(f"refresh token suresi dolmus : id={refresh_token.id}")
        return None
    
    return refresh_token

async def revoke_refresh_token(db: AsyncSession, token:str) -> bool:
    
    """
    refresh tokeni revoke eder logout icin
    is_revoked=True yapar db den silmez audit icin
    """
    
    result= await db.execute(
        select(RefreshToken).where(RefreshToken.token == token)
    )
    
    refresh_token=result.scalar_one_or_none()
    
    if not refresh_token:
        return False
    
    refresh_token.is_revoked= True
    
    await db.commit()
    
    logger.info(f"refresh token revoke edildi: id={refresh_token.id}")
    return True