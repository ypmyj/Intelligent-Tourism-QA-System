// API 响应类型定义
export interface ApiResponse<T = any> {
  data: T
  message: string
  success: boolean
}

// 聊天消息类型
export interface ChatMessage {
  id: string
  content: string
  type: 'user' | 'assistant'
  timestamp: number
  status: 'sending' | 'sent' | 'failed'
  attractionInfo?: AttractionInfo
  sourceDocuments?: Array<{
    content: string
    metadata: any
  }>
}

// 会话类型
export interface ChatSession {
  id: string
  title: string
  messages: ChatMessage[]
  createTime: number
  updateTime: number
}

// 景点信息类型
export interface AttractionInfo {
  name: string
  address: string
  description: string
  openingHours: string
  rating: number
  suggestedVisitTime: string
  bestSeasons: string[]
  ticketPrice: string
  images: string[]
}

// 请求参数类型
export interface ChatRequest {
  question: string
  session_id?: string
}

export interface ChatResponse {
  question: string
  answer: string
  session_id: string
  source_documents: Array<{
    content: string
    metadata: any
  }>
  attraction_info?: AttractionInfo
  query_time?: number
}

// 系统配置类型
export interface SystemConfig {
  apiType: 'dashscope' | 'ollama'
  modelConfig: {
    rerankerModel: string
    embeddingModel: string
  }
  rerankerThreshold: number
  chromaConfig: {
    persistDirectory: string
    collectionName: string
  }
}

// 系统状态类型
export interface SystemHealth {
  status: 'healthy' | 'unhealthy'
  database: boolean
  vectorStore: boolean
  llm: boolean
  timestamp: string
}

// 使用统计类型
export interface UsageStatistics {
  totalQueries: number
  averageResponseTime: number
  sessionCount: number
  todayQueries: number
}

// 会话列表响应类型
export interface SessionsListResponse {
  sessions: string[]
  count: number
}

// 会话信息类型
export interface SessionInfo {
  session_id: string
  title: string
  summary: string
  message_count: number
  created_time: string
  last_activity: string
}

// 带总结的会话列表响应类型
export interface SessionsWithSummariesResponse {
  sessions: SessionInfo[]
  count: number
}

// 会话总结响应类型
export interface SessionSummaryResponse {
  session_id: string
  summary: string
  title: string
}