import logging
from fastapi import Header, HTTPException
from auth_utils import verify_access_token

logger=logging.getLogger(__name__)


async def get_current_user(authorization: str =Header(default=None)) ->dict :
    
    """
    authorization: str = Header(default=None)
    FastAPI'ye "istekteki Authorization header'ını al" diyoruz. Frontend her istekte şunu gönderecek:
    GET /videos
    Authorization: Bearer eyJhbGc...bizim_jwt...
    FastAPI bu header'ın değerini authorization parametresine koyar.
    her korumali endpointten once calisir
    authorization headerindaki jwt yi dogrular
    gecerliyse kullanici bilgisini doner
    """
        # 1. Header var mı?
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header gerekli"
        )

    # 2. "Bearer " prefix'i var mı?
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Token formatı: 'Bearer <token>'"
        )
        
    #3 tokeni ayir
    token=authorization.split(" ", 1)[1]
    
    #4 jwt yi dogrula
    payload= verify_access_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Geçersiz veya süresi dolmuş token"
        )
        
    #5 kullanici bilgisini don
    logger.info(f"Authenticated user: {payload['email']}")
    return payload