import axios from 'axios';

const api = axios.create({
    baseURL: 'http://localhost:8000',
    withCredentials: true,
});

let _token = null;

export function setAccessToken(token) {
    _token = token;
}

api.interceptors.request.use((config) => {
    if (_token) {
        config.headers.Authorization = `Bearer ${_token}`;
    }
    return config;
});

export const addVideo = (url) => api.post('/videos', { url });
export const getAllVideos = () => api.get('/videos');
export const getVideo = (videoId) => api.get(`/videos/${videoId}`);
export const deleteVideo = (videoId) => api.delete(`/videos/${videoId}`);
export const getDueFlashcards = (videoId) => api.get(`/videos/${videoId}/due`);
export const saveProgress = (flashcardId, status) =>
    api.post(`/flashcards/${flashcardId}/progress`, { status });
export const getQuiz = (videoId) => api.get(`/videos/${videoId}/quiz`);
export const saveQuizResult = (videoId, correctAnswers, totalQuestions) =>
    api.post(`/videos/${videoId}/quiz/result`, {
        correct_answers: correctAnswers,
        total_questions: totalQuestions,
    });
export const searchVideos = (query) => api.post('/search', { query });

export default api;
