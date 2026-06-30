import axios from 'axios'

const API = import.meta.env.VITE_API_BASE || '/api'

export const http = axios.create({ baseURL: API })

export const fetchComments = (ordering = '-created_at', page = 1) =>
  http.get('/comments/', { params: { ordering, page } }).then(r => r.data)

export const fetchReplies = (id) =>
  http.get(`/comments/${id}/replies/`).then(r => r.data)

export const fetchCaptcha = () => http.get('/captcha/').then(r => r.data)

export const previewText = (text) =>
  http.post('/preview/', { text }).then(r => r.data)

export const createComment = (form) => {
  const fd = new FormData()
  for (const [k, v] of Object.entries(form)) {
    if (v !== null && v !== undefined && v !== '') fd.append(k, v)
  }
  return http.post('/comments/', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
    .then(r => r.data)
}

export const wsUrl = () => {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${location.host}/ws/comments/`
}
