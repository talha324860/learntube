import { useNavigate } from 'react-router-dom';

function VideoCard({ video, onDelete }) {
    const navigate = useNavigate();

    return (
        <div className="video-card">
            <h3>{video.title || video.url}</h3>
            <p>{video.summary?.slice(0, 150)}...</p>
            <div className="card-actions">
                <button onClick={() => navigate(`/video/${video.video_id}`)}>
                    Çalış →
                </button>
                <button 
                    className="delete-btn"
                    onClick={() => onDelete(video.video_id)}
                >
                    Sil
                </button>
            </div>
        </div>
    );
}

export default VideoCard;