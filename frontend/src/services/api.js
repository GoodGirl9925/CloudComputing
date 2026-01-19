import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Get token from localStorage (Zustand persist storage)
    try {
      const authStorage = localStorage.getItem('auth-storage')
      if (authStorage) {
        const parsed = JSON.parse(authStorage)
        // Support both formats: direct token or nested state
        const token = parsed.token || parsed.state?.token
        if (token) {
          config.headers.Authorization = `Bearer ${token}`
          console.debug('[API] Added Authorization header to request:', config.url)
        } else {
          console.warn('[API] No token found in auth storage')
        }
      } else {
        console.warn('[API] No auth-storage found in localStorage')
      }
    } catch (e) {
      console.error('[API] Failed to parse auth storage:', e)
    }
    return config
  },
  (error) => {
    console.error('[API] Request interceptor error:', error)
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response) => {
    console.debug('[API] Response success:', response.config.url, response.status)
    return response
  },
  (error) => {
    console.error('[API] Response error:', error.config?.url, error.response?.status, error.response?.data)
    if (error.response?.status === 401) {
      // Token expired or invalid
      console.warn('[API] 401 Unauthorized - clearing auth storage and redirecting to login')
      localStorage.removeItem('auth-storage')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api
