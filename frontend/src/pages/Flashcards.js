import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getDueFlashcards, saveProgress } from '../api';

function Flashcards() {
    const { videoId } = useParams();
    const navigate = useNavigate();
    const [flashcards, setFlashcards] = useState([]);
    const [currentIndex, setCurrentIndex] = useState(0);
    const [flipped, setFlipped] = useState(false);
    const [loading, setLoading] = useState(true);
    const [done, setDone] = useState(false);

    useEffect(() => {
        const fetchCards = async () => {
            try {
                const response = await getDueFlashcards(videoId);
                setFlashcards(response.data);
            } catch (err) {
                console.error('Flashcardlar getirilemedi:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchCards();
    }, [videoId]);

    const [showExitModal, setShowExitModal] = useState(false);
    const [exitTarget, setExitTarget] = useState(null);

    // Oturum aktif mi (başlamış ve bitmemiş)
    const isSessionActive = flashcards.length > 0 && !done && !loading;

    // Tarayıcı sekmesi kapatma/yenileme uyarısı
    const handleBeforeUnload = useCallback((e) => {
        if (isSessionActive) {
            e.preventDefault();
            e.returnValue = '';
        }
    }, [isSessionActive]);

    useEffect(() => {
        window.addEventListener('beforeunload', handleBeforeUnload);
        return () => window.removeEventListener('beforeunload', handleBeforeUnload);
    }, [handleBeforeUnload]);

    // Sayfa içi navigasyon guard
    const handleNavigate = (path) => {
        if (isSessionActive) {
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

    const handleFlip = () => setFlipped(!flipped);

    const handleProgress = async (status) => {
        const current = flashcards[currentIndex];
        try {
            await saveProgress(current.id, status);
        } catch (err) {
            console.error('Progress kaydedilemedi:', err);
        }

        if (currentIndex + 1 >= flashcards.length) {
            setDone(true);
        } else {
            setCurrentIndex(currentIndex + 1);
            setFlipped(false);
        }
    };

    if (loading) return <div className="loading">Yükleniyor...</div>;

    if (flashcards.length === 0) return (
        <div className="flashcard-page">
            <div className="quiz-result">
                <div className="icon" style={{fontSize: '4rem'}}>🎉</div>
                <h2>Bugün çalışılacak kart yok!</h2>
                <p style={{color: '#a0a0b0', margin: '1rem 0'}}>Tüm kartları tamamladın.</p>
                <button className="btn-primary" onClick={() => navigate(`/video/${videoId}`)}>
                    Geri Dön
                </button>
            </div>
        </div>
    );

    if (done) return (
        <div className="flashcard-page">
            <div className="quiz-result">
                <div className="icon" style={{fontSize: '4rem'}}>✅</div>
                <h2>Oturum tamamlandı!</h2>
                <p style={{color: '#a0a0b0', margin: '1rem 0'}}>
                    {flashcards.length} kart çalışıldı.
                </p>
                <button className="btn-primary" onClick={() => navigate(`/video/${videoId}`)}>
                    Geri Dön
                </button>
            </div>
        </div>
    );

    const current = flashcards[currentIndex];
    const progress = ((currentIndex) / flashcards.length) * 100;

    return (
        <div className="flashcard-page">
            {/* Animated background orbs */}
            <div className="page-bg">
                <div className="page-orb fc-orb-1" />
                <div className="page-orb fc-orb-2" />
            </div>

            {/* Exit Modal */}
            {showExitModal && (
                <div className="modal-overlay" onClick={cancelExit}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <span className="modal-icon">⚠️</span>
                        <h3>Çalışmayı Yarım Bırakıyorsun?</h3>
                        <p>
                            Çıkarsan bu oturumdaki ilerlemen yarım kalacak. 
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

            {/* Progress Bar */}
            <div style={{width: '100%', maxWidth: '600px'}}>
                <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem'}}>
                    <p style={{color: 'var(--text-secondary)', fontSize: '0.9rem'}}>
                        {currentIndex + 1} / {flashcards.length}
                    </p>
                    <button 
                        className="btn-danger"
                        style={{padding: '0.4rem 1rem', fontSize: '0.8rem'}}
                        onClick={() => handleNavigate(`/video/${videoId}`)}
                    >
                        ✕ Çık
                    </button>
                </div>
                <div className="progress-bar">
                    <div className="progress-fill" style={{width: `${progress}%`}} />
                </div>
            </div>

            {/* Flashcard */}
            <div 
                className={`flashcard ${flipped ? 'flipped' : ''}`}
                onClick={handleFlip}
            >
                <div className="flashcard-inner">
                    {/* Ön Yüz */}
                    <div className="flashcard-front">
                        <span className={`difficulty-badge difficulty-${current.difficulty}`}>
                            {current.difficulty}
                        </span>
                        <p>{current.front}</p>
                    </div>
                    {/* Arka Yüz */}
                    <div className="flashcard-back">
                        <span className={`difficulty-badge difficulty-${current.difficulty}`}>
                            {current.difficulty}
                        </span>
                        <p>{current.back}</p>
                    </div>
                </div>
            </div>

            {/* Hint */}
            {!flipped && (
                <p className="flashcard-hint">👆 Cevabı görmek için karta tıkla</p>
            )}

            {/* Butonlar - sadece kart çevrildikten sonra göster */}
            {flipped && (
                <div className="flashcard-actions">
                    <button 
                        className="btn-unknown"
                        onClick={() => handleProgress('unknown')}
                    >
                        ✗ Bilmedim
                    </button>
                    <button 
                        className="btn-known"
                        onClick={() => handleProgress('known')}
                    >
                        ✓ Bildim
                    </button>
                </div>
            )}
        </div>
    );
}

export default Flashcards;