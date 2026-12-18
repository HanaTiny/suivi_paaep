import { defineStore } from 'pinia'
import api from '../api/client'

const EDITOR_ROLES = ['ADMIN', 'UGP', 'MEAH', 'JIRAMA', 'TASK_FORCE']

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: null,
    user: null,
    ready: false,
  }),
  getters: {
    isAuthenticated: (s) => !!s.token,
    isEditor: (s) => !!s.user && EDITOR_ROLES.includes(s.user.role),
    isAdmin: (s) => !!s.user && s.user.role === 'ADMIN',
  },
  actions: {
    loadFromStorage() {
      this.token = localStorage.getItem('paaep_token')
    },
    async login(username, password) {
      const { data } = await api.post('/api/auth/login', { username, password })
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem('paaep_token', this.token)
    },
    async fetchMe() {
      if (!this.token) {
        this.ready = true
        return
      }
      try {
        const { data } = await api.get('/api/auth/me')
        this.user = data
      } catch (e) {
        this.logout()
      } finally {
        this.ready = true
      }
    },
    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('paaep_token')
    },
  },
})
