def summary_prompt(text: str) -> str:
    return f"""
    Aşağıdaki metni 2-3 cümleyle özetle.
    Sadece özeti yaz, başka hiçbir şey ekleme.
    
    Metin:
    {text}
    """

def final_summary_prompt(summaries: str) -> str:
    return f"""
    Aşağıdaki özet parçalarını birleştirerek
    tutarlı bir video özeti oluştur. 4-6 cümle olsun.
    Sadece özeti yaz, başka hiçbir şey ekleme.
    
    Özetler:
    {summaries}
    """

def flashcard_prompt(text: str) -> str:
    return f"""
    Aşağıdaki eğitim videosu transcript'inden flashcard üret.

    Kurallar:
    - "front" kısa ve net soru veya kavram olmalı
    - "back" açık ve öğretici cevap olmalı
    - difficulty: "easy", "medium", "hard" olmalı
    - En az 1, en fazla 2 flashcard üret
    - SADECE JSON döndür, başka hiçbir şey yazma

    Format:
    {{
        "flashcards": [
            {{
                "front": "Soru veya kavram",
                "back": "Cevap veya açıklama",
                "difficulty": "easy"
            }}
        ]
    }}

    Transcript:
    {text}
    """

def quiz_prompt(text: str) -> str:
    return f"""
    Aşağıdaki eğitim videosu transcript'inden çoktan seçmeli quiz soruları üret.

    Kurallar:
    - Her sorunun tam olarak 4 seçeneği olmalı (A, B, C, D)
    - Sadece 1 doğru cevap olmalı
    - correct_answer sadece "A", "B", "C" veya "D" olmalı
    - difficulty: "easy", "medium", "hard" olmalı
    - En az 1, en fazla 2 soru üret
    - SADECE JSON döndür, başka hiçbir şey yazma

    Format:
    {{
        "questions": [
            {{
                "question": "Soru metni",
                "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
                "correct_answer": "A",
                "difficulty": "medium"
            }}
        ]
    }}

    Transcript:
    {text}
    """