import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { searchVideos } from '../api';
import { useAuth } from '../context/AuthContext';

function Navbar() {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState([]);
    const [showResults, setShowResults] = useState(false);
    const [searching, setSearching] = useState(false);
    const navigate = useNavigate();
    const location = useLocation();
    const { user, logout } = useAuth();

    const handleSearch = async () => {
        if (query.trim().length < 2) {
            setResults([]);
            setShowResults(false);
            return;
        }
        setSearching(true);
        try {
            const response = await searchVideos(query);
            setResults(response.data.results || []);
            setShowResults(true);
        } catch (err) {
            console.error('Arama hatası:', err);
            setResults([]);
        } finally {
            setSearching(false);
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter') handleSearch();
    };

    const handleResultClick = (videoId) => {
        navigate(`/video/${videoId}`);
        setQuery('');
        setResults([]);
        setShowResults(false);
    };

    const handleLogout = async () => {
        await logout();
        navigate('/login');
    };

    const userInitial = user?.email?.[0]?.toUpperCase() || '?';

    return (
        <nav className="navbar">
            <Link to="/" className="navbar-brand">
                🎓 LearnTube
            </Link>

            <div className="navbar-links">
                <Link
                    to="/library"
                    className={`navbar-link ${location.pathname === '/library' ? 'active' : ''}`}
                >
                    📚 Kütüphanem
                </Link>
            </div>

            <div className="search-box">
                <input
                    type="text"
                    placeholder="Video ara..."
                    value={query}
                    onChange={(e) => {
                        setQuery(e.target.value);
                        setShowResults(false);
                        setResults([]);
                    }}
                    onKeyDown={handleKeyDown}
                />
                <button
                    className="search-btn"
                    onClick={handleSearch}
                    disabled={searching || query.trim().length < 2}
                >
                    {searching ? '...' : '🔍 Ara'}
                </button>

                {showResults && (
                    <div className="search-dropdown">
                        {results.length > 0 ? (
                            results.map((video) => (
                                <div
                                    key={video.video_id}
                                    className="search-item"
                                    onClick={() => handleResultClick(video.video_id)}
                                >
                                    <span className="search-item-icon">▶</span>
                                    {video.title || 'İsimsiz Video'}
                                </div>
                            ))
                        ) : (
                            <div className="search-no-result">Sonuç bulunamadı</div>
                        )}
                    </div>
                )}
            </div>

            <div className="navbar-user">
                <div className="user-avatar" title={user?.email}>{userInitial}</div>
                <button className="logout-btn" onClick={handleLogout}>Çıkış</button>
            </div>
        </nav>
    );
}

export default Navbar;
