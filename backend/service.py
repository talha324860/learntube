import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import Video,Flashcard, QuizQuestion, QuizResult, Progress, VideoEmbedding
from transcript import TranscriptResult, get_video_title
from ai import AiResult
from datetime import datetime, timezone, timedelta
from pgvector.sqlalchemy import Vector
from sqlalchemy import func

logger=logging.getLogger(__name__)


class VideoService:
    
    @staticmethod
    async def video_exists(db: AsyncSession, video_id:str) -> bool:
        """video once eklendi mi kontrol et"""
        result=await db.execute(
            select(Video).where(Video.video_id==video_id)
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def save_video(db: AsyncSession, url: str, transcript_result:TranscriptResult, ai_result:AiResult, embeddings: list[dict]) -> Video:
        """Video ve tüm ilişkili verileri (Flashcards & Quizzes) atomik bir şekilde kaydeder."""
        title=get_video_title(transcript_result.video_id)
        try:
            # 1. Ana Video Kaydı
            video = Video(
                video_id=transcript_result.video_id,
                url=url,
                title=title,
                transcript=transcript_result.transcript,
                summary=ai_result.summary,
                language=transcript_result.language
            )
            db.add(video)
            await db.flush() # Video ID'sini üret ama veritabanına henüz tamamen kilitleme

            # 2. Flashcard'ları Liste Olarak Hazırla ve Toplu Ekle
            flashcards = [
                Flashcard(
                    video_id=video.id,
                    front=fc.front,
                    back=fc.back,
                    difficulty=fc.difficulty
                ) for fc in ai_result.flashcards
            ]
            if flashcards:
                db.add_all(flashcards)

            # 3. Quiz Sorularını Liste Olarak Hazırla ve Toplu Ekle
            questions = [
                QuizQuestion(
                    video_id=video.id,
                    question=q.question,
                    choices=q.options,
                    answer=q.correct_answer,
                    difficulty=q.difficulty
                ) for q in ai_result.quiz_questions
            ]
            if questions:
                db.add_all(questions)
            
            if embeddings:
                await VideoService.save_embeddings(db, video, embeddings)
            

            # 4. Hepsi hazırsa tek seferde commit et
            await db.commit()
            await db.refresh(video) # Güncel nesneyi (id vs dahil) döndürmek için

            logger.info(f"Video ve tüm içerikleri başarıyla kaydedildi: {transcript_result.video_id}")
            return video

        except Exception as e:
            await db.rollback() # Bir hata olursa hiçbir şeyi kaydetme, veritabanı temiz kalsın
            logger.error(f"Video kaydedilirken hata oluştu, değişiklikler geri alındı: {e}")
            raise
        
    @staticmethod
    async def get_video(db: AsyncSession, video_id : str) -> Video| None :
        """video id ile video bilgisini getir"""
        
        result= await db.execute(
            select(Video).where(Video.video_id == video_id)
        )
        return result.scalar_one_or_none()
    
    
    @staticmethod
    async def get_all_videos(db : AsyncSession) -> list[Video]:
        
        """TUM VIDEOLARI LISTELERIZ"""
        result= await db.execute(select(Video))
        return result.scalars().all()        
    
    @staticmethod
    async def delete_video(db:AsyncSession, video_id: Video) -> bool:
        "videoyu ve tum iliskili verileri siler"
        video = await VideoService.get_video(db, video_id)
        
        if not video:
            return False
        await db.delete(video)
        await db.commit()
        logger.info(f"video silindi {video_id}")
        return True
    
    #----------------------flashcard fonksiyonlari---------------------
    
    @staticmethod
    async def get_flashcards(db:AsyncSession, video_id: str) -> list[Flashcard]:
        """videoya ait tum flashcardlari getir fonksiyonu"""
        
        video = await VideoService.get_video(db, video_id)
        if not video:
            logger.warning(f"Flashcardlar istenirken video bulunamadı: {video_id}")
            return []
        
        result= await db.execute(
            select(Flashcard).where(Flashcard.video_id==video.id)
        )
        
        cards = result.scalars().all()
        logger.info(f"Video {video_id} için {len(cards)} adet flashcard getirildi.")
        return cards
    
    
    @staticmethod
    async def get_due_flashcards(db: AsyncSession, video_id: str) -> list[Flashcard]:
        """Bugün çalışılması gereken (zamanı gelmiş veya hiç çalışılmamış) flashcardları döndürür."""
        
        # 1. Video kontrolü
        video = await VideoService.get_video(db, video_id)
        if not video:
            logger.warning(f"Video bulunamadığı için çalışılacak kart getirilemedi: {video_id}")
            return []

        now = datetime.now(timezone.utc)
        
        # 2. Sorgu
        result = await db.execute(
            select(Flashcard)
            .outerjoin(Progress, Flashcard.id == Progress.flashcard_id)
            .where(
                Flashcard.video_id == video.id,
                (Progress.id == None) | (Progress.next_review <= now) 
                # Not: Progress.id == None, hiç progress kaydı oluşmamış demektir
            )
        )
        
        # scalars().unique().all() asenkron kullanımda en güvenli yoldur
        cards = result.scalars().unique().all()
        logger.info(f"Video {video_id} için {len(cards)} adet süresi gelmiş kart bulundu.")
        return cards
    
    @staticmethod
    async def save_progress(db: AsyncSession, flashcard_id: int, status: str) -> Progress:
        

        now = datetime.now(timezone.utc)

        # Mevcut progress kaydı var mı?
        result = await db.execute(
            select(Progress).where(Progress.flashcard_id == flashcard_id)
        )
        progress = result.scalar_one_or_none()

        if status == "unknown":
            streak = 0
            next_review = now + timedelta(days=1)
        else:
            current_streak = progress.streak if progress else 0
            streak = current_streak + 1
            intervals = [3, 7, 14, 30]
            days = intervals[min(streak - 1, len(intervals) - 1)]
            next_review = now + timedelta(days=days)

        if progress:
            # Güncelle
            progress.status = status
            progress.streak = streak
            progress.next_review = next_review
        else:
            # İlk kez → yeni satır
            progress = Progress(
                flashcard_id=flashcard_id,
                status=status,
                streak=streak,
                next_review=next_review
            )
            db.add(progress)

        await db.commit()
        await db.refresh(progress) # Güncel veriyi nesneye yansıt
        logger.info(f"Progress güncellendi: Kart:{flashcard_id} | Durum:{status} | Streak:{streak}")
        return progress
    
    #-----------------quiz fonksiyonlari--------------
    
    @staticmethod
    async def get_quiz_questions(db: AsyncSession, video_id: str) -> list[QuizQuestion]:
        """videoya ait quiz sorularini getir"""
        video= await VideoService.get_video(db, video_id)
        
        if not video:
            logger.warning(f"quizquestions istenirken video bulunamadı: {video_id}")
            return []
        
        result= await db.execute(
            select(QuizQuestion).where(QuizQuestion.video_id==video.id)
        )
        
        quiz = result.scalars().all()
        logger.info(f"Video {video_id} için {len(quiz)} adet quizquestions getirildi.")
        return quiz
    
    @staticmethod
    async def save_quiz_result(db:AsyncSession,
                               video_id:str,
                               correct_answers: int,
                               total_questions: int,
                               ) -> QuizResult | None:
        """quiz sonucunu kaydeder"""
        
        video= await VideoService.get_video(db, video_id)
        if not video:
            logger.warning(f"Quiz sonucu kaydedilirken video bulunamadı: {video_id}")
            return None
    
        score=int((correct_answers/total_questions)*100)
        
        result=QuizResult(
            video_id=video.id,
            total_questions=total_questions,
            correct_answers=correct_answers,
            score=score
        )
        
        db.add(result)
        await db.commit()
        logger.info(f"Quiz sonucu kaydedildi: {video_id} → {score}/100")
        return result
    
    @staticmethod
    async def save_embeddings(db: AsyncSession, video: Video, embeddings: list[dict]) -> list[VideoEmbedding]:
        """Embedding listesini DB'ye kaydeder."""
        
        # Tüm nesneleri biriktireceğimiz liste
        embedding_objects = []
        
        for item in embeddings:
            embedding_objects.append(
                VideoEmbedding(
                    video_id=video.id,
                    chunk_index=item["chunk_index"],
                    chunk_text=item["chunk_text"],  # Hata buradaydı, düzeltildi
                    embedding=item["embedding"]
                )
            )
            
        # Toplu olarak veritabanına ekle
        db.add_all(embedding_objects)
        await db.commit()
        
        logger.info(f"Video {video.video_id} için {len(embedding_objects)} embedding kaydedildi")
        
        # İmzadaki sözümüzü tutup listeyi dönüyoruz
        return embedding_objects
        
    @staticmethod
    async def search_similar(db: AsyncSession, query: str, limit: int=5, threshold: float=0.35) -> list[Video]:
        """
        Semantik arama: query embedding'i ile video chunk'larını karşılaştırır.
        Sadece cosine distance < threshold olan sonuçları döndürür.
        threshold=0.35 → sadece gerçekten alakalı sonuçlar gelir.
        """
        from ai import VideoProcessor
        
        processor=VideoProcessor()
        try:
            query_embeddings=await processor.generate_embedding(query)
            if not query_embeddings:
                return []
            
            # Cosine distance hesapla ve threshold ile filtrele
            distance = VideoEmbedding.embedding.cosine_distance(query_embeddings)
            result = await db.execute(
                select(VideoEmbedding, distance.label("distance"))
                .where(distance < threshold)
                .order_by(distance)
                .limit(limit * 3)  # Chunk bazlı limit, video bazlı değil
            )
            rows = result.all()
            
            # Log the distances for debugging
            for row in rows:
                logger.info(f"🔍 Chunk {row[0].chunk_index} (video_id={row[0].video_id}) → distance={row[1]:.4f}")
            
            if not rows:
                logger.info(f"🔍 '{query}' için threshold={threshold} altında sonuç bulunamadı")
                return []
            
            # Video ID'leri unique olarak topla (sırayı koru)
            seen = set()
            unique_video_ids = []
            for row in rows:
                vid = row[0].video_id
                if vid not in seen:
                    seen.add(vid)
                    unique_video_ids.append(vid)
                if len(unique_video_ids) >= limit:
                    break
            
            videos = await db.execute(
                select(Video).where(Video.id.in_(unique_video_ids))
            )
            
            # Sıralamayı korumak için dict kullan
            video_map = {v.id: v for v in videos.scalars().all()}
            return [video_map[vid] for vid in unique_video_ids if vid in video_map]
        
        except Exception as e:
            logger.error(f"Arama hatası: {query} → {e}")
            return []
