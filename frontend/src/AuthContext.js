import { createContext, useContext, useState, useEffect } from 'react';
// import { setAccessToken as setApiToken } from '../api';  ← bunu yoruma al

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [accessToken, setAccessToken] = useState(null);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        setIsLoading(false);
    }, []);

    const loginWithGoogle = async () => {
        console.log("login tıklandı");
    };

    const logout = async () => {
        setAccessToken(null);
    };

    const value = {
        accessToken,
        isLoading,
        isAuthenticated: !!accessToken,
        loginWithGoogle,
        logout,
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
}