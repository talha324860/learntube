import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getVideo } from '../api';

function VideoDetail() {
    const { videoId } = useParams();
    const navigate = useNavigate();
    const [video, setVideo] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchVideo = async () => {
            try {
                const response = await getVideo(videoId);
                setVideo(response.data);
            } catch (err) {
                console.error('Video getirilemedi:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchVideo();
    }, [videoId]);

    if (loading) return <div className="loading">Yükleniyor...</div>;
    if (!video) return <div className="error">Video bulunamadı.</div>;

    return (
        <div className="video-detail">
            {/* Header */}
            <div className="detail-header">
                <h1>📹 {video.title || video.url}</h1>
                <div className="summary-box">
                    <p>{video.summary}</p>
                </div>
            </div>

            {/* Çalışma Seçenekleri */}
            <div className="action-cards">
                <div 
                    className="action-card"
                    onClick={() => navigate(`/video/${videoId}/flashcards`)}
                >
                    <div className="icon">🃏</div>
                    <h3>Flashcard Çalış</h3>
                    <p>Kartları çevir, bildim/bilmedim de</p>
                </div>

                <div 
                    className="action-card"
                    onClick={() => navigate(`/video/${videoId}/quiz`)}
                >
                    <div className="icon">❓</div>
                    <h3>Quiz Çöz</h3>
                    <p>Çoktan seçmeli sorularla kendini test et</p>
                </div>
            </div>

            {/* Geri Dön */}
            <button 
                className="btn-primary"
                onClick={() => navigate('/library')}
                style={{alignSelf: 'flex-start'}}
            >
                ← Kütüphaneye Dön
            </button>
        </div>
    );
}

export default VideoDetail;