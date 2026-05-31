import json
import logging
import re
import asyncio
from typing import Callable, Type, List, Optional # Eksik importlar
from dataclasses import dataclass, field
from pydantic import BaseModel, field_validator
from ollama import AsyncClient
from prompts import summary_prompt, final_summary_prompt, flashcard_prompt, quiz_prompt




logger = logging.getLogger(__name__)
OLLAMA_MODEL = "llama3.1:8b"

#--------Pydantic---------

class FlashCardSchema(BaseModel):
    front: str
    back: str
    difficulty: str
    
    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v):
        if v not in ("easy","medium","hard"):
            raise ValueError(f"Not valid difficulty{v}")
        return v
    
    
    @field_validator("front","back")
    @classmethod
    def validate_not_empty(cls,v):
        if not v.strip():
            raise ValueError("front and back can not be empty")
        return v.strip()
    
class FlashCardListSchema(BaseModel):
    flashcards:list[FlashCardSchema]
    
class QuizQuestionSchema(BaseModel):
    question: str
    options: list[str]
    correct_answer: str
    difficulty: str

    @field_validator("options")
    @classmethod
    def validate_options(cls,v):
        if len(v)!=4:
            raise ValueError("4 secenek olmali")
        return v
    
    @field_validator("correct_answer")
    @classmethod
    def validate_correct_answer(cls,v):
        if v not in ("A","B","C","D"):
            raise ValueError("4 secenek olmali")
        return v
    
    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls,v):
        if v not in ("easy","medium","hard"):
            raise ValueError(f"unvalid difficulty{v}")
        return v
    
class QuizListSchema(BaseModel):
    questions: list[QuizQuestionSchema]



#---- Veri modelleri----
@dataclass(slots=True)
class Flashcards:
    front: str
    back: str
    difficulty: str

@dataclass(slots=True)
class Quizquestion:
    question: str
    options: list[str]
    correct_answer: str
    difficulty: str
    
@dataclass(slots=True)
class AiResult:
    success: bool
    flashcards: list[Flashcards]=field(default_factory=list)
    quiz_questions: list[Quizquestion]=field(default_factory=list)
    summary: str | None=None
    error: str | None=None
    
    


class VideoProcessor:
    def __init__(self,model: str="llama3.1:8b",chunk_size: int = 500):
        self._model=model
        self._client=AsyncClient()
        self._chunk_size = chunk_size
        
    def _chunk_transcript(self, transcript: str, overlap: int = 200) -> list[str]:
        """
        Transcript'i parçalara bölerken her parçanın sonuna 'overlap' kadar 
        kelime ekleyerek bağlam kaybını önler.
        """
        words = transcript.split()
        chunks = []
        
        # Sadece 'chunk_size' kadar değil, 'chunk_size - overlap' kadar ilerliyoruz
        step = self._chunk_size - overlap
        
        for i in range(0, len(words), step):
            # i'den başla, chunk_size kadar al
            chunk = " ".join(words[i : i + self._chunk_size])
            chunks.append(chunk)

            # Eğer metnin sonuna ulaştıysak döngüyü kır
            if i + self._chunk_size >= len(words):
                break

        logger.info(f"Overlap ile {len(chunks)} parça oluşturuldu (Overlap: {overlap} kelime)")
        return chunks
    
    async def _call_ollama(self, prompt: str) -> str | None:
        try:
            response = await self._client.chat(
                model=self._model,
                messages=[{"role": "user", "content": prompt}]
            )
            return response["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama çağrısı başarısız: {e}")
            return None
        
    def _parse_json(self, text: str) -> dict | None:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        try:
            match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
            if match:
                return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
        logger.warning("JSON parse edilemedi")
        return None
    
    async def generate_summary(self,chunks:str) -> str | None:
        
        mini_tasks=[self._call_ollama(summary_prompt(chunk)) for chunk in chunks]
        mini_summaries= await asyncio.gather(*mini_tasks)
        
        valid_summaries=[s for s in mini_summaries if s]
        if not valid_summaries:
            logger.warning("hic mini ozet uretilemedi")
            return None
        
        combined="\n\n".join(valid_summaries)
        final=await self._call_ollama(final_summary_prompt(combined))
        return final.strip() if final else None
    
    async def _process_generic_chunks(
        self,
        chunks:list[str],
        prompt_func:Callable,
        schema_class: Type[BaseModel],
        dataclass_type:Type,
        list_attr:str
    )-> list:
        
        tasks=[self._call_ollama(prompt_func(chunk)) for chunk in chunks]
        responses= await asyncio.gather(*tasks)
        
        final_items=[]
        for i,raw_text in enumerate(responses):
            if not raw_text: continue
            
            parsed=self._parse_json(raw_text)
            if not parsed: continue
            
            try:
                validated=schema_class(**parsed)
                items=getattr(validated,list_attr)
                
                for item in items:
                    final_items.append(dataclass_type(**item.model_dump()))
            except Exception as e:
                logger.warning(f"{dataclass_type.__name__} validation warning chunk{i+1}:{e}")
        return final_items
    
    async def generate_flashcards(self,chunks:list[str])->list[Flashcards]:
        return await self._process_generic_chunks(
            chunks,flashcard_prompt,FlashCardListSchema,Flashcards,"flashcards"
        )
        
    async def generate_quiz(self,chunks:list[str])->list[Quizquestion]:
        return await self._process_generic_chunks(
            chunks,quiz_prompt,QuizListSchema,Quizquestion,"questions"
        )
        
    async def process_video(self,transcript:str)-> AiResult:
        chunks=self._chunk_transcript(transcript)
        
        results=await asyncio.gather(
            self.generate_summary(chunks),
            self.generate_flashcards(chunks),
            self.generate_quiz(chunks),
            return_exceptions=True
        )
        summary = results[0] if not isinstance(results[0], Exception) else None
        flashcards = results[1] if not isinstance(results[1], Exception) else []
        quiz_questions = results[2] if not isinstance(results[2], Exception) else []

        if isinstance(results[0], Exception):
            logger.warning(f"Özet üretilemedi: {results[0]}")
        if isinstance(results[1], Exception):
            logger.error(f"Flashcard üretilemedi: {results[1]}")
        if isinstance(results[2], Exception):
            logger.error(f"Quiz üretilemedi: {results[2]}")

        if not flashcards and not quiz_questions:
            return AiResult(success=False, error="Flashcard veya quiz üretilemedi")

        return AiResult(
            success=True,
            summary=summary,
            flashcards=flashcards,
            quiz_questions=quiz_questions
        )
        
    async def generate_embeddings(self, transcript: str) -> list[dict]:
        """Transcript'i chunk'lara böler ve her chunk için embedding üretir."""
        chunks = self._chunk_transcript(transcript)
        results = []
    
        for i, chunk in enumerate(chunks):
            try:
                response = await self._client.embeddings(
                    model="nomic-embed-text",
                    prompt=chunk
                )
                results.append({
                    "chunk_index": i,
                    "chunk_text": chunk,
                    "embedding": response["embedding"]
                })
            except Exception as e:
                logger.error(f"Chunk {i} embedding hatası: {e}")
                continue
            
        logger.info(f"{len(results)} chunk embedding üretildi")
        return results
    
    async def generate_embedding(self, text:str) -> list[float]:
        
        try:
            response= await self._client.embeddings(
                model="nomic-embed-text",
                prompt=text
            )
            return response["embedding"]
        
        except Exception as e:
            logger.error(f"Embedding üretilemedi: {e}")
            return None