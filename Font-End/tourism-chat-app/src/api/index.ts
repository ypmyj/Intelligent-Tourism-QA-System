import request from '@/utils/request'
import type { ChatRequest, ChatResponse, SystemHealth, UsageStatistics, SessionSummaryResponse, SessionsWithSummariesResponse, SessionInfo } from '@/types'

// API 服务类
export class ApiService {
  // 聊天问答API
  static async chat(data: ChatRequest): Promise<ChatResponse> {
    const response = await request.post('/qa', data)
    return response
  }

  // 系统健康检查API
  static async getHealth(): Promise<SystemHealth> {
    const response = await request.get('/health')
    return response
  }

  // 获取系统配置API
  static async getConfig(): Promise<any> {
    const response = await request.get('/config')
    return response
  }

  // 获取会话历史API
  static async getSession(sessionId: string): Promise<any> {
    const response = await request.get(`/sessions/${sessionId}`)
    return response
  }

  // 创建新会话API
  static async createSession(): Promise<any> {
    const response = await request.post('/sessions')
    return response
  }

  // 获取使用统计API
  static async getStats(): Promise<UsageStatistics> {
    const response = await request.get('/stats')
    return response
  }

  // 清理会话API
  static async clearSession(sessionId: string): Promise<any> {
    const response = await request.delete(`/sessions/${sessionId}`)
    return response
  }

  // 列出所有会话API
  static async listSessions(): Promise<{ sessions: string[], count: number }> {
    const response = await request.get('/sessions')
    return response
  }

  // 获取带总结的会话列表API
  static async listSessionsWithSummaries(): Promise<SessionsWithSummariesResponse> {
    const response = await request.get('/sessions/with-summaries')
    return response
  }

  // 获取会话总结API
  static async getSessionSummary(sessionId: string): Promise<SessionSummaryResponse> {
    const response = await request.get(`/sessions/${sessionId}/summary`)
    return response
  }

  // 生成会话总结API
  static async generateSessionSummary(sessionId: string): Promise<SessionSummaryResponse> {
    const response = await request.post(`/sessions/${sessionId}/summary`)
    return response
  }

  // 流式聊天问答API
  static async streamChat(data: ChatRequest, onChunk: (chunk: any) => void, onComplete?: () => void, onError?: (error: any) => void): Promise<void> {
    try {
      const response = await fetch(`${request.defaults.baseURL}/qa/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body?.getReader()
      if (!reader) {
        throw new Error('无法获取响应流')
      }

      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || '' // 保留最后一个不完整的行

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              onChunk(data)

              if (data.type === 'end') {
                onComplete?.()
                return
              } else if (data.type === 'error') {
                onError?.(new Error(data.message))
                return
              }
            } catch (e) {
              console.warn('解析流数据失败:', e)
            }
          }
        }
      }
    } catch (error) {
      console.error('流式请求失败:', error)
      onError?.(error)
    }
  }
}

export default ApiService