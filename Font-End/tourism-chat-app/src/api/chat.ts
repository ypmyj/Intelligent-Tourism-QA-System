import request from '@/utils/request'
import type { ChatRequest, ChatResponse, ChatSession, SystemConfig, SystemHealth, UsageStatistics } from '@/types'

// 发送聊天消息
export const sendChatMessage = (data: ChatRequest) => {
  return request.post<ChatResponse>('/qa', data)
}

// 获取会话历史
export const getSessionHistory = (sessionId: string) => {
  return request.get<ChatSession>(`/sessions/${sessionId}`)
}

// 删除会话
export const deleteSession = (sessionId: string) => {
  return request.delete(`/sessions/${sessionId}`)
}

// 获取系统配置
export const getSystemConfig = () => {
  return request.get<SystemConfig>('/config')
}

// 获取系统健康状态
export const getSystemHealth = () => {
  return request.get<SystemHealth>('/health')
}

// 获取使用统计
export const getUsageStatistics = () => {
  return request.get<UsageStatistics>('/statistics')
}