import asyncio
import logging
from database import init_db, get_db
from transcript import get_transcript, extract_video_id
from ai import VideoProcessor
from service import VideoService

logging.basicConfig(level=logging.INFO)

async def test_faz3():
    await init_db()
    
    async with get_db() as db:
        # 1. Flashcard'ları getir
        flashcards = await VideoService.get_flashcards(db, "WZNu2AbQKCs")
        print(f"Toplam flashcard: {len(flashcards)}")
        
        # 2. İlk 3 flashcard'a progress kaydet
        print("\n--- Progress Test ---")
        await VideoService.save_progress(db, flashcards[0].id, "known")
        await VideoService.save_progress(db, flashcards[1].id, "unknown")
        await VideoService.save_progress(db, flashcards[2].id, "known")
        print("3 flashcard için progress kaydedildi")
        
        # 3. Due flashcard'ları getir
        due = await VideoService.get_due_flashcards(db, "WZNu2AbQKCs")
        print(f"Bugün çalışılacak flashcard: {len(due)}")
        
        # 4. Quiz sonucu kaydet
        print("\n--- Quiz Test ---")
        quiz_questions = await VideoService.get_quiz_questions(db, "WZNu2AbQKCs")
        print(f"Toplam quiz sorusu: {len(quiz_questions)}")
        
        result = await VideoService.save_quiz_result(db, "WZNu2AbQKCs", correct_answers=7, total_questions=10)
        print(f"Quiz skoru: {result.score}/100")

asyncio.run(test_faz3())