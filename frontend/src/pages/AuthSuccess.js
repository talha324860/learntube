import { useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

function AuthSuccess() {
    const [searchParams] = useSearchParams();
    const { handleAuthSuccess } = useAuth();
    const navigate = useNavigate();

    useEffect(() => {
        const token = searchParams.get('access_token');
        if (token) {
            handleAuthSuccess(token);
            navigate('/', { replace: true });
        } else {
            navigate('/login', { replace: true });
        }
    }, []);

    return (
        <div className="loading-screen">
            <div className="loading-spinner" />
            <p style={{ color: 'var(--text-secondary)', marginTop: '1.25rem', fontSize: '0.9rem' }}>
                Giriş yapılıyor...
            </p>
        </div>
    );
}

export default AuthSuccess;
