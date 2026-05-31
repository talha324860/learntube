import { useState } from 'react';
import { addVideo } from '../api';

function Home() {
    const [url, setUrl] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');

    const handleAddVideo = async () => {
        if (!url.trim()) {
            setError('URL boş olamaz');
            return;
        }
        setLoading(true);
        setError('');
        setSuccess('');
        try {
            const response = await addVideo(url);
            setUrl('');

            // Eğer backend saniye yolladıysa göster, yoksa sadece eklendi yaz
            const timeInfo = response.data.processing_time_seconds
                ? `\n(⏱️ İşlenme: ${response.data.processing_time_seconds}sn | 🕒 Video: ${response.data.video_duration_minutes}dk | 📝 ${response.data.word_count} kelime)`
                : '';

            setSuccess(`"${response.data.title || 'Video'}" başarıyla eklendi!${timeInfo}`);
            setTimeout(() => setSuccess(''), 8000); // Süreyi görebilmek için 8 saniyeye çıkardık
        } catch (err) {
            setError(err.response?.data?.detail || 'Video eklenirken hata oluştu');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="home">
            {/* Animated background orbs */}
            <div className="page-bg">
                <div className="page-orb home-orb-1" />
                <div className="page-orb home-orb-2" />
                <div className="page-orb home-orb-3" />
            </div>

            {/* Hero Section */}
            <div className="hero-section">
                <span className="hero-emoji">🎓</span>
                <h1>YouTube'dan Öğren</h1>
                <p>
                    Herhangi bir YouTube videosunu yapıştır, yapay zeka ile
                    flashcard ve quiz oluştursun. Öğrenmeye hemen başla!
                </p>
            </div>

            {/* Video Ekleme */}
            <div className="add-video">
                <h2>Video Ekle</h2>
                <div className="input-group">
                    <input
                        type="text"
                        placeholder="YouTube URL yapıştır..."
                        value={url}
                        onChange={(e) => { setUrl(e.target.value); setError(''); }}
                        onKeyDown={(e) => e.key === 'Enter' && !loading && handleAddVideo()}
                    />
                    <button onClick={handleAddVideo} disabled={loading}>
                        {loading ? '⏳ İşleniyor...' : '🚀 Ekle'}
                    </button>
                </div>
                {error && <p className="error">⚠ {error}</p>}
                {loading && <p className="loading">Video işleniyor, bu birkaç dakika sürebilir...</p>}
                {success && <p style={{ color: 'var(--success)', marginTop: '0.75rem', fontSize: '0.88rem', textAlign: 'center', whiteSpace: 'pre-line' }}>✓ {success}</p>}
            </div>
        </div>
    );
}

export default Home;