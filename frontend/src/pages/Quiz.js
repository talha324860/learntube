import { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getQuiz, saveQuizResult } from '../api';
import confetti from 'canvas-confetti';

function Quiz() {
    const { videoId } = useParams();
    const navigate = useNavigate();
    const [questions, setQuestions] = useState([]);
    const [currentIndex, setCurrentIndex] = useState(0);
    const [selectedAnswer, setSelectedAnswer] = useState(null);
    const [isAnswered, setIsAnswered] = useState(false);
    const [correctCount, setCorrectCount] = useState(0);
    const [loading, setLoading] = useState(true);
    const [finished, setFinished] = useState(false);
    const [score, setScore] = useState(0);
    const [displayScore, setDisplayScore] = useState(0);
    const [showExitModal, setShowExitModal] = useState(false);
    const [exitTarget, setExitTarget] = useState(null);
    const rafRef = useRef(null);

    // Quiz aktif mi (başlamış ve bitmemiş)
    const isQuizActive = questions.length > 0 && !finished && !loading;

    useEffect(() => {
        const fetchQuiz = async () => {
            try {
                const response = await getQuiz(videoId);
                setQuestions(response.data);
            } catch (err) {
                console.error('Quiz getirilemedi:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchQuiz();
    }, [videoId]);

    // Tarayıcı sekmesi kapatma/yenileme uyarısı
    const handleBeforeUnload = useCallback((e) => {
        if (isQuizActive) {
            e.preventDefault();
            e.returnValue = '';
        }
    }, [isQuizActive]);

    useEffect(() => {
        window.addEventListener('beforeunload', handleBeforeUnload);
        return () => window.removeEventListener('beforeunload', handleBeforeUnload);
    }, [handleBeforeUnload]);

    // Score count-up animation + confetti when quiz finishes
    useEffect(() => {
        if (!finished) return;

        const duration = 1400;
        const startTime = performance.now();

        const tick = (now) => {
            const elapsed = now - startTime;
            const t = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - t, 3);
            setDisplayScore(Math.round(eased * score));
            if (t < 1) {
                rafRef.current = requestAnimationFrame(tick);
            }
        };
        rafRef.current = requestAnimationFrame(tick);

        if (score >= 80) {
            setTimeout(() => {
                confetti({ particleCount: 140, spread: 80, origin: { y: 0.55 }, colors: ['#7c6ff7', '#a78bfa', '#c084fc', '#ffffff'] });
            }, 600);
        }

        return () => { if (rafRef.current) cancelAnimationFrame(rafRef.current); };
    }, [finished, score]);

    // Sayfa içi navigasyon guard
    const handleNavigate = (path) => {
        if (isQuizActive) {
            setExitTarget(path);
            setShowExitModal(true);
        } else {
            navigate(path);
        }
    };

    const confirmExit = () => {
        setShowExitModal(false);
        if (exitTarget) {
            navigate(exitTarget);
        }
    };

    const cancelExit = () => {
        setShowExitModal(false);
        setExitTarget(null);
    };

    const handleAnswer = (option, index) => {
        if (isAnswered) return;

        setSelectedAnswer(index);
        setIsAnswered(true);

        const current = questions[currentIndex];
        const correctLetter = current.answer;
        const selectedLetter = String.fromCharCode(65 + index);

        if (selectedLetter === correctLetter) {
            setCorrectCount(prev => prev + 1);
        }
    };

    const handleNext = async () => {
        if (currentIndex + 1 >= questions.length) {
            const finalScore = Math.round((correctCount / questions.length) * 100);
            setScore(finalScore);
            setFinished(true);

            try {
                await saveQuizResult(videoId, correctCount, questions.length);
            } catch (err) {
                console.error('Skor kaydedilemedi:', err);
            }
        } else {
            setCurrentIndex(currentIndex + 1);
            setSelectedAnswer(null);
            setIsAnswered(false);
        }
    };

    const getOptionClass = (index) => {
        if (!isAnswered) return 'quiz-option';
        const selectedLetter = String.fromCharCode(65 + index);
        const correctLetter = questions[currentIndex].answer;

        if (selectedLetter === correctLetter) return 'quiz-option correct';
        if (index === selectedAnswer) return 'quiz-option wrong';
        return 'quiz-option';
    };

    if (loading) return <div className="loading">Yükleniyor...</div>;

    if (questions.length === 0) return (
        <div className="quiz-page">
            <div className="quiz-result">
                <p>Quiz sorusu bulunamadı.</p>
                <button className="btn-primary" onClick={() => navigate(`/video/${videoId}`)}>
                    Geri Dön
                </button>
            </div>
        </div>
    );

    if (finished) return (
        <div className="quiz-page">
            <div className="quiz-result">
                <div className="score-circle">
                    <span>{displayScore}</span>
                    <span>/ 100</span>
                </div>
                <h2 style={{marginBottom: '0.5rem'}}>
                    {score >= 80 ? '🎉 Harika!' : score >= 50 ? '👍 İyi iş!' : '💪 Daha çok çalış!'}
                </h2>
                <p style={{color: 'var(--text-secondary)', marginBottom: '2rem'}}>
                    {questions.length} sorudan {correctCount} tanesini doğru yaptın.
                </p>
                <div style={{display: 'flex', gap: '1rem', justifyContent: 'center'}}>
                    <button className="btn-primary" onClick={() => navigate(`/video/${videoId}`)}>
                        Geri Dön
                    </button>
                    <button 
                        className="btn-primary"
                        onClick={() => {
                            setCurrentIndex(0);
                            setSelectedAnswer(null);
                            setIsAnswered(false);
                            setCorrectCount(0);
                            setFinished(false);
                        }}
                    >
                        Tekrar Çöz
                    </button>
                </div>
            </div>
        </div>
    );

    const current = questions[currentIndex];
    const progress = ((currentIndex) / questions.length) * 100;

    return (
        <div className="quiz-page">
            {/* Exit Modal */}
            {showExitModal && (
                <div className="modal-overlay" onClick={cancelExit}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <span className="modal-icon">⚠️</span>
                        <h3>Quiz'den Çıkmak İstiyorsun?</h3>
                        <p>
                            Çıkarsan sonuçların kaydedilmeyecek. 
                            Emin misin?
                        </p>
                        <div className="modal-actions">
                            <button className="btn-cancel" onClick={cancelExit}>
                                Devam Et
                            </button>
                            <button className="btn-confirm-danger" onClick={confirmExit}>
                                Çık
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Progress */}
            <div style={{width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <p style={{marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem'}}>
                    Soru {currentIndex + 1} / {questions.length}
                </p>
                <button 
                    className="btn-danger"
                    style={{padding: '0.4rem 1rem', fontSize: '0.8rem'}}
                    onClick={() => handleNavigate(`/video/${videoId}`)}
                >
                    ✕ Çık
                </button>
            </div>
            <div style={{width: '100%'}}>
                <div className="progress-bar">
                    <div className="progress-fill" style={{width: `${progress}%`}} />
                </div>
            </div>

            {/* Soru */}
            <div className="quiz-question">
                <span className={`difficulty-badge difficulty-${current.difficulty}`}>
                    {current.difficulty}
                </span>
                <h2 style={{marginTop: '1rem'}}>{current.question}</h2>

                <div className="quiz-options" style={{marginTop: '1.5rem'}}>
                    {current.choices.map((choice, index) => (
                        <button
                            key={index}
                            className={getOptionClass(index)}
                            onClick={() => handleAnswer(choice, index)}
                        >
                            {choice}
                        </button>
                    ))}
                </div>
            </div>

            {/* Sonraki buton */}
            {isAnswered && (
                <button 
                    className="btn-primary"
                    onClick={handleNext}
                    style={{alignSelf: 'flex-end'}}
                >
                    {currentIndex + 1 >= questions.length ? 'Sonucu Gör →' : 'Sonraki →'}
                </button>
            )}
        </div>
    );
}

export default Quiz;