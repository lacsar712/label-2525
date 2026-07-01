import { defineStore } from 'pinia'
import request from '@/utils/request'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    userInfo: JSON.parse(localStorage.getItem('userInfo') || '{}'),
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    role: (state) => state.userInfo.role
  },
  actions: {
    async login(loginForm) {
      const res = await request.post('/auth/login', loginForm)
      const { access_token, user } = res.data
      this.token = access_token
      this.userInfo = user
      localStorage.setItem('token', access_token)
      localStorage.setItem('userInfo', JSON.stringify(user))
    },
    async register(registerForm) {
      return request.post('/auth/register', registerForm)
    },
    logout() {
      this.token = ''
      this.userInfo = {}
      localStorage.removeItem('token')
      localStorage.removeItem('userInfo')
    },
    async updateProfile(profile) {
      const res = await request.put('/auth/profile', profile)
      this.userInfo = { ...this.userInfo, ...res.data }
      localStorage.setItem('userInfo', JSON.stringify(this.userInfo))
    },
    async changePassword(passwords) {
      return request.put('/auth/password', passwords)
    }
  }
})
