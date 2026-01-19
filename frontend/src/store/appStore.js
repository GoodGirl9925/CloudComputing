import { create } from 'zustand'

export const useKnowledgeBaseStore = create((set, get) => ({
  knowledgeBases: [],
  currentKnowledgeBase: null,
  loading: false,
  error: null,

  setKnowledgeBases: (knowledgeBases) => set({ knowledgeBases }),

  setCurrentKnowledgeBase: (kb) => set({ currentKnowledgeBase: kb }),

  addKnowledgeBase: (kb) => set((state) => ({
    knowledgeBases: [...state.knowledgeBases, kb]
  })),

  updateKnowledgeBase: (id, data) => set((state) => ({
    knowledgeBases: state.knowledgeBases.map(kb =>
      kb.id === id ? { ...kb, ...data } : kb
    ),
    currentKnowledgeBase: state.currentKnowledgeBase?.id === id
      ? { ...state.currentKnowledgeBase, ...data }
      : state.currentKnowledgeBase
  })),

  removeKnowledgeBase: (id) => set((state) => ({
    knowledgeBases: state.knowledgeBases.filter(kb => kb.id !== id),
    currentKnowledgeBase: state.currentKnowledgeBase?.id === id
      ? null
      : state.currentKnowledgeBase
  })),

  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error })
}))

export const useQuestionStore = create((set, get) => ({
  questions: [],
  currentQuestion: null,
  answers: {},
  gradingResults: [],
  loading: false,

  setQuestions: (questions) => set({ questions }),

  setCurrentQuestion: (question) => set({ currentQuestion: question }),

  setAnswer: (questionId, answer) => set((state) => ({
    answers: { ...state.answers, [questionId]: answer }
  })),

  setGradingResults: (results) => set({ gradingResults: results }),

  addGradingResult: (result) => set((state) => ({
    gradingResults: [...state.gradingResults, result]
  })),

  clearAnswers: () => set({ answers: {}, gradingResults: [] }),

  setLoading: (loading) => set({ loading })
}))

export const useErrorBookStore = create((set, get) => ({
  errors: [],
  summary: null,
  weakPoints: [],
  loading: false,

  setErrors: (errors) => set({ errors }),

  setSummary: (summary) => set({ summary }),

  setWeakPoints: (weakPoints) => set({ weakPoints }),

  markReviewed: (errorId, mastered = false) => set((state) => ({
    errors: state.errors.map(e =>
      e.id === errorId ? { ...e, reviewed: true, mastered } : e
    )
  })),

  removeError: (errorId) => set((state) => ({
    errors: state.errors.filter(e => e.id !== errorId)
  })),

  setLoading: (loading) => set({ loading })
}))

export const useChatStore = create((set, get) => ({
  conversations: [],
  currentConversation: null,
  messages: [],
  loading: false,

  setConversations: (conversations) => set({ conversations }),

  setCurrentConversation: (conversation) => set({
    currentConversation: conversation,
    messages: conversation?.messages || []
  }),

  addMessage: (message) => set((state) => ({
    messages: [...state.messages, message]
  })),

  clearMessages: () => set({ messages: [], currentConversation: null }),

  setLoading: (loading) => set({ loading })
}))
