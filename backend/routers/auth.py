import os
import logging
import secrets
from fastapi import APIRouter, HTTPException, Response, Cookie
from fastapi.responses import RedirectResponse
import httpx
from database import get_db
from models import User
from sqlalchemy import select
from datetime import datetime, timezone
from auth_utils import (
    create_access_token,
    generate_refresh_token,
    save_refresh_token,
    verify_refresh_token,
    revoke_refresh_token
)

logger=logging.getLogger(__name__)

router=APIRouter(prefix="/auth",tags=["auth"])

# Google OAuth ayarları (.env'den)
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")

@router.get("/google")
async def google_login():
    """
    Kullaniciyi googlein login sayfasina yonlendirir.
    Frontend bu endpointi cagirir, donen URLe redirect olur
    """
    
    # CSRF koruması için rastgele state üret
    state = secrets.token_urlsafe(32)
    
    
    google_auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth" # Google'ın authorization endpoint'i
        f"?client_id={GOOGLE_CLIENT_ID}" #Google Console'dan aldığın ID. "Ben LearnTube uygulamasıyım" demek.
        f"&redirect_uri={GOOGLE_REDIRECT_URI}" # Google işini bitirince kullanıcıyı nereye geri yollayacak
        f"&response_type=code" #"Bana authorization code ver" (Authorization Code Flow)
        f"&scope=openid email profile" # OIDC! "openid" eklediğimiz için bu artık OIDC flow'u. Email ve profil bilgisini istiyoruz.
        f"&state={state}" #CSRF koruması
        f"&access_type=offline" #Google'dan refresh token da iste (Google'ın kendi refresh token'ı, bizimki değil)
        f"&prompt=consent" #Her seferinde izin ekranını göster 
    )
    
    return {"auth_url":google_auth_url, "state": state} #Frontend'e auth_url ve state dönüyoruz. Frontend bu URL'e kullanıcıyı yönlendirecek. Kullanıcı Google'da login olup izin verdikten sonra Google onu redirect_uri'ye geri yollayacak.

@router.get("/google/callback")
async def google_callback(code:str, state:str):
    """
    google kullaniciyi buraya yonlendirir
    urlde ?code=......&state=...... parametreleri gelir
    """
    
    # --- ADIM 1: Code'u Google'a gönder, token al ---
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={ 
                "code": code, #Google'ın verdiği authorization code
                "client_id": GOOGLE_CLIENT_ID, # "Ben gerçekten LearnTube'üm" kanıtı
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code" # "Bu bir code takası"
            }
        ) #Google cevap olarak access_token ve id_token dönüyor.
        
        
    if token_response.status_code!=200:
        logger.error(f"google token hatasi: {token_response.text}")
        raise HTTPException(status_code=400, detail="google ile giris basarisiz")
    token_data=token_response.json()
    
    # --- ADIM 2: ID token'ı doğrula ---
    async with httpx.AsyncClient() as client:
        userinfo_response=await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"}
        )
        
    if userinfo_response.status_code !=200:
        logger.error(f"Google userinfo hatası: {userinfo_response.text}")
        raise HTTPException(status_code=400, detail="Kullanıcı bilgisi alınamadı")
    
    google_user=userinfo_response.json()
    # google_user = {
    #     "sub": "1234567890",        ← Google ID
    #     "email": "ali@gmail.com",
    #     "name": "Ali Veli",
    #     "picture": "https://..."
    # }
    
    # --- ADIM 3: Kullanıcıyı DB'ye kaydet veya güncelle ---
    
    async with get_db() as db:
        result=await db.execute(
            select(User).where(User.google_id==google_user["sub"])
        )
        user=result.scalar_one_or_none()
        
        if user:
            # Mevcut kullanıcı - son login'i güncelle
            user.last_login = datetime.now(timezone.utc)
            user.name = google_user.get("name")
            user.picture = google_user.get("picture")
        else:
            # Yeni kullanıcı - oluştur
            user = User(
                google_id=google_user["sub"],
                email=google_user["email"],
                name=google_user.get("name"),
                picture=google_user.get("picture"),
                last_login=datetime.now(timezone.utc)
            )
            db.add(user)
            
        await db.flush()  # user.id üretilsin

        # --- ADIM 4: Kendi token'larımızı üret ---
        ##Şimdi bizim sistemimizin token'larını üretiyoruz:
        access_token=create_access_token(user.id, user.email)
        refresh_token=generate_refresh_token()
        await save_refresh_token(db,user.id,refresh_token)
        
        await db.commit()
        
        
    # --- ADIM 5: Response oluştur ---
    # Access token → JSON body'de (frontend memory'de saklar)
    # Refresh token → HTTP-only cookie'de (XSS'ten korunur)
    
    response = RedirectResponse(
        url=f"http://localhost:3000/auth/success?access_token={access_token}"
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,       # JavaScript erişemez (XSS koruması)
        secure=False,        # localhost'ta False, production'da True
        samesite="lax",      # CSRF koruması
        max_age=7 * 24 * 60 * 60,  # 7 gün (saniye cinsinden)
        path="/auth"         # Sadece /auth endpoint'lerine gönderilsin
    )
    
    logger.info(f"Google login başarılı: {user.email}")
    return response

@router.post("/refresh")
async def refresh_access_token(refresh_token: str = Cookie(default=None)):
    #Bu FastAPI'nin özel sözdizimi. "HTTP request'indeki cookie'lerden refresh_token isimli olanı al" demek. Hatırla, endpoint 2'de biz bu cookie'yi set etmiştik:
    
    """
    Access token expire oldugunda frontend buraya gelir
    http only cookiedeki refresh token ile yeni access token alir
    """
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token bulunamadı")
    
    async with get_db() as db:
        #refresh tokeni db den dogrula
        token_record=await verify_refresh_token(db,refresh_token)
        
        if not token_record:
            raise HTTPException(status_code=401, detail="Geçersiz refresh token")

        #kullaniciyi bul
        result=await db.execute(
            select(User).where(User.id==token_record.user_id)
        )
        user=result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
        
        new_access_token = create_access_token(user.id, user.email)
    
    return{"access token": new_access_token}

@router.post("/logout")
async def logout(response: Response, refresh_token:str= Cookie(default=None)):
    """
    Refresh tokeni revoke eder ve cookiyei siler
    """
    
    if refresh_token:
        async with get_db() as db:
            await revoke_refresh_token(db, refresh_token)
    
    #cookiyei browserdan sil
    response.delete_cookie(
        key="refresh_token",
        path="/auth",
        httponly=True,
        samesite="lax"
    )
    
    return {"message": "cikis yapildi"}