import { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';
import { setAccessToken as syncApiToken } from '../api';

const AuthContext = createContext(null);
const API_BASE = 'http://localhost:8000';

export function AuthProvider({ children }) {
    const [accessToken, setAccessToken] = useState(null);
    const [user, setUser] = useState(null);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        syncApiToken(accessToken);
    }, [accessToken]);

    useEffect(() => {
        const tryRefresh = async () => {
            try {
                const res = await axios.post(`${API_BASE}/auth/refresh`, {}, { withCredentials: true });
                const token = res.data['access token'];
                if (token) {
                    setAccessToken(token);
                    const payload = JSON.parse(atob(token.split('.')[1]));
                    setUser({ id: payload.sub, email: payload.email });
                }
            } catch {
                // Geçerli oturum yok
            } finally {
                setIsLoading(false);
            }
        };
        tryRefresh();
    }, []);

    const loginWithGoogle = async () => {
        try {
            const res = await axios.get(`${API_BASE}/auth/google`);
            sessionStorage.setItem('oauth_state', res.data.state);
            window.location.href = res.data.auth_url;
        } catch (err) {
            console.error('Google login başlatılamadı:', err);
        }
    };

    const handleAuthSuccess = (token) => {
        setAccessToken(token);
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            setUser({ id: payload.sub, email: payload.email });
        } catch {}
    };

    const logout = async () => {
        try {
            await axios.post(`${API_BASE}/auth/logout`, {}, { withCredentials: true });
        } catch {}
        setAccessToken(null);
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{
            accessToken,
            user,
            isLoading,
            isAuthenticated: !!accessToken,
            loginWithGoogle,
            handleAuthSuccess,
            logout,
        }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) throw new Error('useAuth must be used within AuthProvider');
    return context;
}
