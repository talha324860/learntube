import { useState, useEffect } from 'react';
import { getAllVideos, deleteVideo } from '../api';
import VideoCard from '../components/VideoCard';

function Library() {
    const [videos, setVideos] = useState([]);
    const [loading, setLoading] = useState(true);
    const [deleteTargetId, setDeleteTargetId] = useState(null);

    useEffect(() => {
        fetchVideos();
    }, []);

    const fetchVideos = async () => {
        try {
            const response = await getAllVideos();
            setVideos(response.data);
        } catch (err) {
            console.error('Videolar getirilemedi:', err);
        } finally {
            setLoading(false);
        }
    };

    const handleDeleteRequest = (videoId) => {
        setDeleteTargetId(videoId);
    };

    const confirmDelete = async () => {
        try {
            await deleteVideo(deleteTargetId);
            await fetchVideos();
        } catch (err) {
            console.error('Video silinemedi:', err);
        } finally {
            setDeleteTargetId(null);
        }
    };

    const cancelDelete = () => setDeleteTargetId(null);

    if (loading) return <div className="loading">Yükleniyor...</div>;

    return (
        <div className="library-page">
            {/* Delete Confirm Modal */}
            {deleteTargetId && (
                <div className="modal-overlay" onClick={cancelDelete}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <span className="modal-icon">🗑️</span>
                        <h3>Videoyu Sil</h3>
                        <p>Bu videoyu ve tüm flashcard/quiz verilerini silmek istediğine emin misin?</p>
                        <div className="modal-actions">
                            <button className="btn-cancel" onClick={cancelDelete}>İptal</button>
                            <button className="btn-confirm-danger" onClick={confirmDelete}>Sil</button>
                        </div>
                    </div>
                </div>
            )}

            <div className="library-header">
                <h1>
                    📚 Kütüphanem
                    <span>({videos.length} video)</span>
                </h1>
            </div>

            {videos.length === 0 ? (
                <p className="empty">
                    Henüz video eklenmedi. Anasayfadan bir YouTube URL yapıştırarak başla!
                </p>
            ) : (
                <div className="video-grid">
                    {videos.map((video) => (
                        <VideoCard
                            key={video.video_id}
                            video={video}
                            onDelete={handleDeleteRequest}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}

export default Library;
