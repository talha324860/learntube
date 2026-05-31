import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Login from './pages/Login';
import Home from './pages/Home';
import Library from './pages/Library';
import VideoDetail from './pages/VideoDetail';
import Flashcards from './pages/Flashcards';
import Quiz from './pages/Quiz';
import AuthSuccess from './pages/AuthSuccess';
import './App.css';

function PrivateLayout() {
    const { isAuthenticated, isLoading } = useAuth();

    if (isLoading) {
        return (
            <div className="loading-screen">
                <div className="loading-spinner" />
            </div>
        );
    }

    if (!isAuthenticated) return <Navigate to="/login" replace />;

    return (
        <>
            <Navbar />
            <div className="container">
                <Outlet />
            </div>
        </>
    );
}

function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <Routes>
                    <Route path="/login" element={<Login />} />
                    <Route path="/auth/success" element={<AuthSuccess />} />
                    <Route element={<PrivateLayout />}>
                        <Route path="/" element={<Home />} />
                        <Route path="/library" element={<Library />} />
                        <Route path="/video/:videoId" element={<VideoDetail />} />
                        <Route path="/video/:videoId/flashcards" element={<Flashcards />} />
                        <Route path="/video/:videoId/quiz" element={<Quiz />} />
                    </Route>
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </AuthProvider>
        </BrowserRouter>
    );
}

export default App;
