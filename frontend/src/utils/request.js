import axios from 'axios'
import { ElMessage } from 'element-plus'

const service = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 用于防止重复显示错误消息
let isShowingError = false

// 显示错误消息（防止重复）
const showError = (message, callback) => {
  if (isShowingError) return
  isShowingError = true
  
  ElMessage({
    message: message,
    type: 'error',
    duration: 3000,
    grouping: true,
    onClose: () => {
      isShowingError = false
      if (callback) callback()
    }
  })
}

// 处理登录过期
const handleUnauthorized = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('userInfo')
  setTimeout(() => {
    window.location.href = '/login'
  }, 1500)
}

// 请求拦截器
service.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`
    }
    
    // 过滤空参数，避免传递空字符串给后端导致类型验证失败
    if (config.params) {
      const filteredParams = {}
      for (const key in config.params) {
        const value = config.params[key]
        // 只保留非空值（null, undefined, 空字符串都会被过滤）
        if (value !== null && value !== undefined && value !== '') {
          filteredParams[key] = value
        }
      }
      config.params = filteredParams
    }
    
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
service.interceptors.response.use(
  response => {
    const res = response.data
    
    // 二进制数据直接返回
    if (response.config.responseType === 'blob') {
      return response
    }
    
    // 业务成功
    if (res.code === 200) {
      return res
    }
    
    // 业务失败 - 显示后端返回的错误消息
    if (res.code === 401) {
      showError(res.message || '登录已过期，请重新登录', handleUnauthorized)
    } else {
      showError(res.message || '操作失败')
    }
    
    return Promise.reject(new Error(res.message || 'Error'))
  },
  error => {
    // HTTP 错误处理 - 只显示一个精准的提示
    let message = '服务暂时不可用，请稍后重试'
    let callback = null
    
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          message = data?.detail || '登录已过期，请重新登录'
          callback = handleUnauthorized
          break
        case 403:
          message = data?.detail || '没有权限执行此操作'
          break
        case 404:
          message = data?.detail || '请求的资源不存在'
          break
        case 422:
          message = data?.message || data?.detail || '请求参数错误'
          break
        case 500:
          message = data?.detail || '服务器处理出错，请稍后重试'
          break
        default:
          message = data?.detail || data?.message || '操作失败，请稍后重试'
      }
    } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
      message = '请求超时，请检查网络后重试'
    }
    
    showError(message, callback)
    return Promise.reject(error)
  }
)

export default service
