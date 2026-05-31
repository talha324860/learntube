from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, JSON, Boolean
from datetime import datetime, timezone
from pgvector.sqlalchemy import Vector


Base=declarative_base() # tum tablolar burdan miras aliyor o yuzden anliyorlarki videoclass bir veritabani tablosudur onu psqlde olusturmayi biliyorum

class Video(Base):
    __tablename__="videos"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    video_id=Column(String(20), unique=True, nullable=False, index=True)
    url=Column(String(500),nullable=False)
    transcript=Column(Text,nullable=False)
    summary=Column(Text,nullable=True)
    language=Column(String(10),nullable=True)
    created_at=Column(DateTime(timezone=True), default=lambda:datetime.now(timezone.utc))
    title = Column(String(500), nullable=True)  # ← ekle

    #------Relationships------
    flashcards=relationship("Flashcard",back_populates="video",cascade="all, delete-orphan") #video.flashcards
    quiz_questions=relationship("QuizQuestion",back_populates="video",cascade="all, delete-orphan") #video.quiz_questions
    quiz_results=relationship("QuizResult",back_populates="video",cascade="all, delete-orphan")
    embeddings=relationship("VideoEmbedding",back_populates="video", cascade="all, delete-orphan")
    
class Flashcard(Base):
    __tablename__="flashcards"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    video_id=Column(Integer,ForeignKey("videos.id"), nullable=False)
    front=Column(Text,nullable=False)
    back=Column(Text,nullable=False)
    difficulty=Column(String(10), nullable=False)
    created_at=Column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc))
    
    #------Relationships------
    video = relationship("Video", back_populates="flashcards") #flashcard.video 
    progress=relationship("Progress",back_populates="flashcard",cascade="all, delete-orphan")
    
    
class QuizQuestion(Base):
    __tablename__="quiz_questions"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    video_id=Column(Integer,ForeignKey("videos.id"), nullable=False)
    question=Column(Text,nullable=False)
    choices= Column(JSON,nullable=False)
    answer=Column(String(1),nullable=False)
    difficulty=Column(String(10), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    #------Relationships-------
    video = relationship("Video", back_populates="quiz_questions") #quizquestion.video 

class Progress(Base):
    __tablename__="progress"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    flashcard_id= Column(Integer, ForeignKey("flashcards.id"),nullable=False)
    status = Column(String(10), nullable=False)
    streak= Column(Integer, default=0, nullable=False)
    next_review = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    #---------Relationships------------
    flashcard=relationship("Flashcard",back_populates="progress") 

class QuizResult(Base):
    __tablename__="quiz_results"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    video_id=Column(Integer,ForeignKey("videos.id"), nullable=False)
    total_questions = Column(Integer, nullable=False)
    correct_answers = Column(Integer, nullable=False)
    score = Column(Integer, nullable=False)  # 0-100
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    #---------Relationships------------
    video = relationship("Video", back_populates="quiz_results")
    
    
class VideoEmbedding(Base):
    __tablename__ = "video_embeddings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)  # kaçıncı chunk
    chunk_text = Column(Text, nullable=False)       # chunk'ın metni
    embedding = Column(Vector(768), nullable=False)
    
    
    #---------Relationships------------
    video = relationship("Video", back_populates="embeddings")
    
    
    
class User(Base):
    __tablename__="users"
    
    id=Column(Integer, primary_key=True, autoincrement=True)
    google_id=Column(String(100), unique=True, nullable=False, index=True)
    email= Column(String(255), unique=True, nullable=False, index=True)
    name=Column(String(255), nullable=True)
    picture=Column(String(500), nullable=True)
    created_at=Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_login=Column(DateTime(timezone=True),nullable=True)
    
    #-------------Relationships--------
    refresh_tokens=relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")

class RefreshToken(Base):
    __tablename__="refresh_tokens"

    id=Column(Integer, primary_key=True, autoincrement=True)
    user_id=Column(Integer, ForeignKey("users.id"), nullable=False)
    token=Column(String(255), unique=True, nullable=False, index=True)
    expires_at=Column(DateTime(timezone=True),nullable=False)
    created_at=Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_revoked=Column(Boolean, default=False, nullable=False)
    
    #-------------Relationships--------
    user=relationship("User",back_populates="refresh_tokens")