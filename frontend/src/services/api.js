import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('fixmate_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !window.location.pathname.match(/^\/(login|register)?$/)) {
      localStorage.removeItem('fixmate_token')
      localStorage.removeItem('fixmate_user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
  deleteData: (deleteAccount = false) => api.delete(`/auth/delete-data?delete_account=${deleteAccount}`),
}

export const deviceAPI = {
  getProfile: () => api.get('/device/profile'),
  detect: (data = {}) => api.post('/device/detect', data),
}

export const diagnosisAPI = {
  start: (data) => api.post('/diagnosis/start', data),
  get: (id) => api.get(`/diagnosis/${id}`),
  followUp: (data) => api.post('/diagnosis/follow-up', data),
}

export const chatAPI = {
  sendMessage: (data) => api.post('/chat/message', data),
  history: (params = {}) => api.get('/chat/history', { params }),
  uploadFile: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/chat/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const diagnosticsAPI = {
  systemInfo: () => api.get('/diagnostics/system-info'),
  run: (data) => api.post('/diagnostics/run', data),
}

export const solutionsAPI = {
  approve: (data) => api.post('/solutions/approve', data),
  reject: (data) => api.post('/solutions/reject', data),
  verify: (data) => api.post('/solutions/verify', data),
}

export const incidentsAPI = {
  list: () => api.get('/incidents'),
  get: (id) => api.get(`/incidents/${id}`),
}

export const memoryAPI = {
  summary: () => api.get('/memory/summary'),
  retain: (data) => api.post('/memory/retain', data),
  recall: (data) => api.post('/memory/recall', data),
  reflect: (data) => api.post('/memory/reflect', data),
  seedStarter: () => api.post('/memory/seed-starter'),
}

export const healthAPI = {
  check: () => api.get('/health'),
}

export default api
