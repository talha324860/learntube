from fastapi import FastAPI, HTTPException  
from contextlib import asynccontextmanager
import time
from database import init_db, get_db
from service import VideoService
from pydantic import BaseModel
from transcript import extract_video_id
from transcript import get_transcript
from ai import VideoProcessor
import asyncio
import logging
from fastapi import FastAPI, HTTPException, Depends
from routers.auth import router as auth_router
from dependecies import get_current_user

logger=logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield #uygulama baslarken tablolari olustururuz
    
    #uygulama kapanirken yapilcaklar
    print("sunucu kapandi")
    
app=FastAPI(
    title="Learn Tube API",
    description="Youtube videolarindan flashcard ve quiz uret",
    version="1.0.0",
    lifespan=lifespan
)
app.include_router(auth_router)
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class VideoRequest(BaseModel):
    url:str
    
#----------video ekle


@app.post("/videos")
async def add_video(request:VideoRequest, user=Depends(get_current_user)):
    async with get_db()as db:
       #daha once eklendi mi
       
        video_id=extract_video_id(request.url)
        
        if not video_id:
            raise HTTPException(status_code=400, detail="Geçersiz YouTube URL'i")
        if await VideoService.video_exists(db, video_id):
            raise HTTPException(status_code=409, detail="Bu video zaten eklendi")

    start_time = time.time()
    transcript_result=get_transcript(request.url)
    
    if not transcript_result.success:
        raise HTTPException(status_code=400, detail=transcript_result.error)

    processor=VideoProcessor()
    
    results = await asyncio.gather(
            processor.process_video(transcript_result.transcript),
            processor.generate_embeddings(transcript_result.transcript),
            return_exceptions=True
        )

    ai_result = results[0]
    embeddings = results[1]

    if isinstance(ai_result, Exception):
        logger.error(f"AI hatası: {ai_result}")
        raise HTTPException(status_code=500, detail="Video işlenirken hata oluştu")

    if isinstance(embeddings, Exception):
        logger.warning(f"Embedding üretilemedi: {embeddings}")
        embeddings = []  # kritik değil, devam et

    if not ai_result.success:
        raise HTTPException(status_code=500, detail=ai_result.error)
    
    async with get_db() as db:
        video= await VideoService.save_video(db, request.url, transcript_result, ai_result, embeddings)
        
    elapsed_time = time.time() - start_time
    duration_min = (transcript_result.duration_seconds or 0) / 60
    logger.info(f"⏱️ Video işleme tamamlandı: {elapsed_time:.2f} saniye ({video.title}) | {transcript_result.word_count} kelime | {duration_min:.1f} dakika")
        
    return{
        "video_id": video.video_id,
        "summary": video.summary,
        "title" : video.title,
        "flashcard_count": len(ai_result.flashcards),
        "quiz_count": len(ai_result.quiz_questions),
        "embeddings_count": len(embeddings),
        "processing_time_seconds": round(elapsed_time, 2),
        "word_count": transcript_result.word_count,
        "video_duration_minutes": round((transcript_result.duration_seconds or 0) / 60, 2)
    }
    
    #-------------------------------tum videolari getir
    
@app.get("/videos")
async def get_all_videos(user=Depends(get_current_user)):
    async with get_db() as db:
        videos = await VideoService.get_all_videos(db)
    return [
        {
            "video_id": v.video_id,
            "url": v.url,
            "title": v.title,
            "summary": v.summary,
            "created_at": v.created_at
        }
        for v in videos
    ]
    #------------------- tekli video getir
    
@app.get("/videos/{video_id}")
async def get_video(video_id: str, user=Depends(get_current_user)):
    
    async with get_db() as db:
        video = await VideoService.get_video(db, video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video bulunamadı")

    return{
        "video_id":video.video_id,
        "url": video.url,
        "title": video.title,
        "summary": video.summary,
        "language": video.language,
        "created_at":video.created_at
    }
    
    #------------- video sil
    
@app.delete("/videos/{video_id}")
async def delete_video(video_id: str, user=Depends(get_current_user)):
    async with get_db() as db:
        
        success = await VideoService.delete_video(db, video_id)
        if not success:
            raise HTTPException(status_code=404, detail="Video bulunamadı")
        return {"message": f"video silindi {video_id}"}
    
    
    
    #-------------- flashcard getir
    
@app.get("/videos/{video_id}/flashcards")
async def get_flashcards(video_id: str, user=Depends(get_current_user)):
    async with get_db() as db:
        flashcards= await VideoService.get_flashcards(db, video_id)
    if not flashcards:
        raise HTTPException(status_code=404, detail="Flashcard bulunamadı")
    return [
        {
            "id": flashcard.id,
            "front": flashcard.front,
            "back": flashcard.back,
            "difficulty": flashcard.difficulty
        }
        for flashcard in flashcards
    ]
    
    
#----- ------------------------- bugun calisacak flashcardlar
@app.get("/videos/{video_id}/due")
async def get_due_flashcards(video_id: str, user=Depends(get_current_user)):
    async with get_db() as db:
        flashcards= await VideoService.get_due_flashcards(db,video_id)
    return [
        {
            "id": fc.id,
            "front": fc.front,
            "back": fc.back,
            "difficulty": fc.difficulty
        }
        for fc in flashcards
    ]

#-----------------------------bilip bilmediklerin ilerleme kaydetmek icin
class ProgressRequest(BaseModel):
    status: str
        
@app.post("/flashcards/{flashcard_id}/progress")
async def save_progress(flashcard_id: int, request: ProgressRequest, user=Depends(get_current_user)):
    if request.status not in ("known", "unknown"):
        raise HTTPException(status_code=400, detail="Status 'known' veya 'unknown' olmalı")

    async with get_db() as db:
        progress= await VideoService.save_progress(db, flashcard_id, request.status)
        
    return {
        "flashcard_id": flashcard_id,
        "status": progress.status,
        "streak": progress.streak,
        "next_review": progress.next_review
    }
    
#----------- quiz sorulari getir

@app.get("/videos/{video_id}/quiz")
async def get_quiz(video_id: str, user=Depends(get_current_user)):
    
    async with get_db() as db:
        quiz=await VideoService.get_quiz_questions(db,video_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz sorulari bulunamadı")
    
    return[
        {
            "id": q.id,
            "question": q.question,
            "choices": q.choices,
            "difficulty": q.difficulty
        }
        for q in quiz
    ]
    
class QuizResultRequest(BaseModel):
    correct_answers:int
    total_questions:int
    
@app.post("/videos/{video_id}/quiz/result")
async def save_quiz_result(video_id: str, request: QuizResultRequest, user=Depends(get_current_user)):
    
    if request.correct_answer > request.total_questions:
        raise HTTPException(status_code=400, detail="Doğru cevap sayısı toplam sorudan fazla olamaz")

    async with get_db() as db:
        result = await VideoService.save_quiz_result(
            db,
            video_id,
            correct_answers=request.correct_answer,
            total_questions=request.total_questions
            )
        
    if not result:
        raise HTTPException(status_code=404, detail="Video bulunamadı")

    return {
            "video_id": video_id,
            "correct_answer": request.correct_answer,
            "total_questions": request.total_questions,
            "score": result.score
        }
    

class SearchRequest(BaseModel):
    query: str
    limit: int= 5
    
@app.post("/search")
async def search_video(request: SearchRequest, user=Depends(get_current_user)):
    
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Arama metni boş olamaz")

    async with get_db() as db:
        videos= await VideoService.search_similar(db, query=request.query, limit=request.limit)
    
    if not videos:
        return {"results": [], "message": "Sonuç bulunamadı"}

    return {
            "results": [
                {
                    "video_id": v.video_id,
                    "title": v.title,
                    "url": v.url,
                    "summary": v.summary
                }
                for v in videos
            ]
        }