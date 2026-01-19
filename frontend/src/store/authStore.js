import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import api from '../services/api'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      loading: false,
      error: null,

      login: async (email, password) => {
        set({ loading: true, error: null })
        try {
          const formData = new FormData()
          formData.append('username', email)
          formData.append('password', password)

          const response = await api.post('/auth/login', formData, {
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
          })

          const { access_token } = response.data
          api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

          // Fetch user info
          const userResponse = await api.get('/auth/me')

          set({
            token: access_token,
            user: userResponse.data,
            isAuthenticated: true,
            loading: false
          })

          return { success: true }
        } catch (error) {
          set({
            loading: false,
            error: error.response?.data?.detail || 'Login failed'
          })
          return { success: false, error: error.response?.data?.detail }
        }
      },

      register: async (email, username, password) => {
        set({ loading: true, error: null })
        try {
          await api.post('/auth/register', { email, username, password })
          set({ loading: false })
          return { success: true }
        } catch (error) {
          set({
            loading: false,
            error: error.response?.data?.detail || 'Registration failed'
          })
          return { success: false, error: error.response?.data?.detail }
        }
      },

      logout: () => {
        delete api.defaults.headers.common['Authorization']
        set({
          user: null,
          token: null,
          isAuthenticated: false
        })
      },

      updateUser: (userData) => {
        set({ user: { ...get().user, ...userData } })
      },

      initAuth: () => {
        const token = get().token
        if (token) {
          api.defaults.headers.common['Authorization'] = `Bearer ${token}`
        }
      }
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        isAuthenticated: state.isAuthenticated
      })
    }
  )
)

// Initialize auth on load
useAuthStore.getState().initAuth()
