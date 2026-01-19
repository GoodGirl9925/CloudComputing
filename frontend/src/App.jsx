import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { App as AntApp } from 'antd'
import { useAuthStore } from './store/authStore'
import MainLayout from './components/common/MainLayout'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import KnowledgeBasePage from './pages/KnowledgeBasePage'
import KnowledgeBaseDetailPage from './pages/KnowledgeBaseDetailPage'
import QuestionsPage from './pages/QuestionsPage'
import QuizPage from './pages/QuizPage'
import CodeQuestionPage from './pages/CodeQuestionPage'
import ErrorBookPage from './pages/ErrorBookPage'
import KnowledgeGraphPage from './pages/KnowledgeGraphPage'
import ChatPage from './pages/ChatPage'
import DebugAuthPage from './pages/DebugAuthPage'

// Protected route component
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated } = useAuthStore()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return children
}

function App() {
  return (
    <AntApp>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Protected routes */}
          <Route path="/" element={
            <ProtectedRoute>
              <MainLayout />
            </ProtectedRoute>
          }>
            <Route index element={<DashboardPage />} />
            <Route path="knowledge-bases" element={<KnowledgeBasePage />} />
            <Route path="knowledge-base/:id" element={<KnowledgeBaseDetailPage />} />
            <Route path="questions/:kbId" element={<QuestionsPage />} />
            <Route path="quiz/:kbId" element={<QuizPage />} />
            <Route path="code/:kbId" element={<CodeQuestionPage />} />
            <Route path="errorbook/:kbId" element={<ErrorBookPage />} />
            <Route path="knowledge-graph/:kbId" element={<KnowledgeGraphPage />} />
            <Route path="chat/:kbId" element={<ChatPage />} />
            <Route path="debug-auth" element={<DebugAuthPage />} />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AntApp>
  )
}

export default App
