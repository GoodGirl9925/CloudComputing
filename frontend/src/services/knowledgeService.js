import api from './api'

// Knowledge Base APIs
export const knowledgeBaseService = {
  list: () => api.get('/upload/knowledge-bases'),

  get: (id) => api.get(`/upload/knowledge-base/${id}`),

  create: (data) => api.post('/upload/knowledge-base', data),

  delete: (id) => api.delete(`/upload/knowledge-base/${id}`),

  uploadDocument: (kbId, file, onProgress) => {
    const formData = new FormData()
    formData.append('file', file)

    return api.post(`/upload/document/${kbId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000, // 60 second timeout for large files
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(percent)
        }
      }
    })
  },

  getDocumentStatus: (docId) => api.get(`/upload/document/${docId}/status`),

  deleteDocument: (docId) => api.delete(`/upload/document/${docId}`)
}

// Question APIs
export const questionService = {
  generate: (data) => api.post('/questions/generate', data),

  generateCode: (params) => api.post('/questions/generate-code', null, { params }),

  list: (kbId, params) => api.get(`/questions/list/${kbId}`, { params }),

  get: (id) => api.get(`/questions/${id}`),

  delete: (id) => api.delete(`/questions/${id}`),

  createQuiz: (params) => api.post('/questions/quiz', null, { params }),

  getQuiz: (quizId) => api.get(`/questions/quiz/${quizId}`)
}

// Grading APIs
export const gradingService = {
  submit: (data) => api.post('/grading/submit', data),

  submitBatch: (data) => api.post('/grading/submit-batch', data),

  submitQuiz: (quizId, answers) => api.post(`/grading/quiz/${quizId}/submit`, answers),

  runCode: (questionId, code) => api.post('/grading/code/run', null, {
    params: { question_id: questionId, code }
  })
}

// Knowledge Graph APIs
export const knowledgeGraphService = {
  getGraph: (kbId) => api.get(`/knowledge/graph/${kbId}`),

  getNodeDetail: (nodeId) => api.get(`/knowledge/node/${nodeId}`),

  getWeakPoints: (kbId) => api.get(`/knowledge/weak-points/${kbId}`)
}

// Error Book APIs
export const errorBookService = {
  list: (kbId, params) => api.get(`/errorbook/list/${kbId}`, { params }),

  getSummary: (kbId) => api.get(`/errorbook/summary/${kbId}`),

  getError: (errorId) => api.get(`/errorbook/error/${errorId}`),

  markReviewed: (errorId, mastered = false) => api.post(`/errorbook/error/${errorId}/review`, null, {
    params: { mastered }
  }),

  generateReviewQuestions: (kbId, count = 5) => api.post(`/errorbook/generate-review/${kbId}`, null, {
    params: { count }
  }),

  getWeaknessAnalysis: (kbId) => api.get(`/errorbook/weakness-analysis/${kbId}`),

  deleteError: (errorId) => api.delete(`/errorbook/error/${errorId}`)
}

// Chat APIs
export const chatService = {
  sendMessage: (data) => api.post('/chat/message', data),

  analyzeAnswer: (data) => api.post('/chat/analyze-answer', data),

  listConversations: (kbId) => api.get('/chat/conversations', {
    params: { knowledge_base_id: kbId }
  }),

  getConversation: (convId) => api.get(`/chat/conversation/${convId}`),

  deleteConversation: (convId) => api.delete(`/chat/conversation/${convId}`)
}

// User APIs
export const userService = {
  getStats: () => api.get('/auth/stats'),

  updateSettings: (data) => api.put('/auth/me', null, { params: data })
}