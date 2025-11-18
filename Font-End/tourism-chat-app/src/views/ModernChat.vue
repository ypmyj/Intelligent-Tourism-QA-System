<template>
  <div class="modern-chat-app">
    <!-- 顶部导航栏 -->
    <header class="app-header">
      <div class="header-left">
        <button class="menu-toggle" @click="toggleSidebar">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 12h18M3 6h18M3 18h18"/>
          </svg>
        </button>
        <h1 class="app-title">智能旅游助手</h1>
      </div>
      <div class="header-center">
        <div class="model-selector">
          <select v-model="selectedModel" class="model-dropdown">
            <option value="qwen3:1.7b">Qwen3 1.7B</option>
            <option value="qwen:latest">Qwen Latest</option>
          </select>
        </div>
      </div>
      <div class="header-right">
        <div class="system-status-indicator">
          <div :class="['status-dot', systemStatus]"></div>
          <span>{{ statusText }}</span>
        </div>
      </div>
    </header>

    <div class="app-body">
      <!-- 左侧会话列表面板 -->
      <aside :class="['sidebar-panel', { collapsed: !sidebarOpen }]">
        <div class="sidebar-content">
          <div class="new-chat-container">
            <button class="new-chat-btn" @click="createNewSession">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 5v14M5 12h14"/>
              </svg>
              新建对话
            </button>
          </div>

          <div class="sessions-section">
            <div class="section-header">
              <h3>会话历史</h3>
              <button class="refresh-btn" @click="refreshSessions" :disabled="isRefreshingSessions">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M1 4v6h6M23 20v-6h-6"/>
                  <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15"/>
                </svg>
              </button>
            </div>
            <div class="sessions-list">
              <div
                v-for="session in availableSessions"
                :key="session.session_id"
                :class="['session-item', { active: session.session_id === sessionId }]"
                @click="onSessionChange(session.session_id)"
              >
                <div class="session-icon">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                  </svg>
                </div>
                <div class="session-info">
                  <div class="session-title">{{ session.title }}</div>
                  <div class="session-summary">{{ session.summary }}</div>
                  <div class="session-meta">
                    <span class="session-time">{{ session.message_count }} 条消息</span>
                    <span class="session-time" v-if="session.created_time">{{ formatSessionTime(session.created_time) }}</span>
                  </div>
                </div>
                <button class="session-delete" @click.stop="deleteSession(session.session_id)">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2m3 0v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6h14zM10 11v6M14 11v6"/>
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <!-- 中间聊天区域 -->
      <main class="chat-area">
        <div class="chat-container">
          <div class="messages-container" ref="messagesContainer">
            <div
              v-for="message in messages"
              :key="message.id"
              :class="['message', message.type, { 'loading': message.status === 'sending' }]"
            >
              <div class="message-content">
                <!-- Think标签区域 -->
                <div v-if="message.thinkContent && message.thinkContent.trim()" class="think-section">
                  <div class="think-header" @click="message.showThink = !message.showThink">
                    <span class="think-toggle">
                      {{ message.showThink ? '🙈 隐藏思考过程' : '🤔 显示思考过程' }}
                    </span>
                  </div>
                  <div v-show="message.showThink" class="think-content">
                    <pre>{{ message.thinkContent }}</pre>
                  </div>
                </div>
                <!-- 实际回答内容 -->
                <div class="message-text" v-html="formatMessage(message.displayContent || message.content)"></div>

                <!-- 来源文档 -->
                <div v-if="message.sourceDocuments && message.sourceDocuments.length > 0" class="source-documents">
                  <details>
                    <summary>📚 参考来源 ({{ message.sourceDocuments.length }})</summary>
                    <ul>
                      <li v-for="(doc, index) in message.sourceDocuments.slice(0, 3)" :key="index">
                        {{ doc.content.substring(0, 100) }}...
                      </li>
                    </ul>
                  </details>
                </div>
              </div>
              <div class="message-time">{{ formatTime(message.timestamp) }}</div>

              <div v-if="message.status === 'sending'" class="loading-indicator">
                <div class="loading-dots">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          </div>

          <div class="input-area">
            <div class="input-container">
              <textarea
                v-model="inputText"
                placeholder="输入您的问题..."
                @keydown.enter.exact.prevent="sendMessage"
                @keydown.enter.shift.exact="inputText += '\n'"
                :disabled="isLoading"
                rows="1"
                ref="textareaRef"
                class="message-input"
              ></textarea>
              <button
                @click="sendMessage"
                :disabled="!inputText.trim() || isLoading"
                class="send-button"
              >
                <svg v-if="!isLoading" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/>
                </svg>
                <div v-else class="loading-spinner"></div>
              </button>
            </div>
            <div class="input-footer">
              <span class="input-hint">按 Enter 发送，Shift+Enter 换行</span>
              <span class="response-time" v-if="lastResponseTime">{{ lastResponseTime }}ms</span>
            </div>
          </div>
        </div>
      </main>

      <!-- 右侧信息面板 -->
      <aside class="info-panel">
        <div class="panel-content">
          <div class="panel-section">
            <h3>系统信息</h3>
            <div class="info-items">
              <div class="info-item">
                <span class="info-label">模型</span>
                <span class="info-value">{{ selectedModel }}</span>
              </div>
              <div class="info-item">
                <span class="info-label">会话ID</span>
                <span class="info-value">{{ sessionId.slice(-8) }}...</span>
              </div>
              <div class="info-item">
                <span class="info-label">消息数</span>
                <span class="info-value">{{ messages.length }}</span>
              </div>
              <div class="info-item">
                <span class="info-label">状态</span>
                <span class="info-value">{{ statusText }}</span>
              </div>
            </div>
          </div>

          <div class="panel-section">
            <h3>连接状态</h3>
            <div class="connection-status">
              <div class="status-item">
                <div :class="['status-indicator', systemStatus]"></div>
                <span>系统状态</span>
              </div>
              <div class="status-item">
                <div class="status-indicator connected"></div>
                <span>后端服务</span>
              </div>
              <div class="status-item">
                <div class="status-indicator connected"></div>
                <span>向量数据库</span>
              </div>
            </div>
          </div>

          <div class="panel-section">
            <h3>设置</h3>
            <div class="settings-items">
              <div class="setting-item">
                <label class="setting-label">
                  <input type="checkbox" v-model="autoShowThink" />
                  自动显示思考过程
                </label>
              </div>
              <div class="setting-item">
                <label class="setting-label">
                  <input type="checkbox" v-model="enableNotifications" />
                  启用通知
                </label>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import ApiService from '@/api'
import type { ChatMessage, ChatResponse, SessionInfo, SessionSummaryResponse } from '@/types'

// 响应式数据
const inputText = ref('')
const messages = ref<ChatMessage[]>([
  {
    id: '1',
    content: '您好！我是智能旅游助手，可以为您提供四川旅游景点的相关信息。请问有什么可以帮助您的吗？',
    type: 'assistant',
    timestamp: Date.now(),
    status: 'sent',
    showThink: false
  }
])
const isLoading = ref(false)
const sessionId = ref('')
const systemStatus = ref<'connected' | 'disconnected' | 'unknown'>('unknown')
const statusText = ref('检测系统状态中...')
const lastResponseTime = ref(0)
const messagesContainer = ref<HTMLElement>()
const textareaRef = ref<HTMLTextAreaElement>()
const availableSessions = ref<SessionInfo[]>([])
const isRefreshingSessions = ref(false)
const sidebarOpen = ref(true)
const selectedModel = ref('qwen3:1.7b')
const autoShowThink = ref(false)
const enableNotifications = ref(true)

// 切换侧边栏
const toggleSidebar = () => {
  sidebarOpen.value = !sidebarOpen.value
}

// 处理think标签
const parseThinkTags = (content: string) => {
  const thinkRegex = /<think>([\s\S]*?)<\/think>/i
  const match = content.match(thinkRegex)

  if (match) {
    return {
      thinkContent: match[1].trim(),
      displayContent: content.replace(thinkRegex, '').trim()
    }
  }

  return {
    thinkContent: '',
    displayContent: content
  }
}

// 格式化消息内容
const formatMessage = (content: string) => {
  return content
    .replace(/\n/g, '<br>')
    .replace(/•/g, '&nbsp;&nbsp;•')
    .replace(/(\d+\.\s)/g, '<br>$1')
}

// 获取会话显示名称
const getSessionDisplayName = (session: string) => {
  if (session.includes('test_')) {
    return `测试会话 - ${session.split('_').pop()?.slice(-6)}`
  } else if (session.includes('session_')) {
    return `会话 - ${session.split('_').pop()?.slice(-6)}`
  }
  return session
}

// 格式化会话时间
const formatSessionTime = (timestamp: string) => {
  if (!timestamp) return ''
  try {
    const date = new Date(parseInt(timestamp))
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    const diffDays = Math.floor(diffHours / 24)

    if (diffDays > 0) {
      return `${diffDays}天前`
    } else if (diffHours > 0) {
      return `${diffHours}小时前`
    } else {
      return '刚刚'
    }
  } catch (error) {
    return timestamp
  }
}

// 刷新会话列表
const refreshSessions = async () => {
  if (isRefreshingSessions.value) return

  isRefreshingSessions.value = true
  try {
    const response = await ApiService.listSessionsWithSummaries()
    availableSessions.value = response.sessions || []

    // 如果没有会话且当前没有会话ID，创建一个新会话
    if (availableSessions.value.length === 0 && !sessionId.value) {
      const newSessionResponse = await ApiService.createSession()
      sessionId.value = newSessionResponse.session_id
      console.log('创建新会话:', sessionId.value)
    }

    // 确保当前会话在列表中
    const currentSessionExists = availableSessions.value.some(session => session.session_id === sessionId.value)
    if (sessionId.value && !currentSessionExists) {
      // 如果当前会话不在列表中，可能是本地会话，重新获取列表
      await refreshSessions()
      return
    }

    // 如果有会话但当前没有会话ID，选择第一个会话
    if (!sessionId.value && availableSessions.value.length > 0) {
      sessionId.value = availableSessions.value[0].session_id
      console.log('选择第一个会话:', sessionId.value)
    }
  } catch (error) {
    console.error('获取会话列表失败:', error)
    ElMessage.error('获取会话列表失败')
  } finally {
    isRefreshingSessions.value = false
  }
}

// 切换会话
const onSessionChange = async (newSessionId: string) => {
  if (newSessionId === sessionId.value) return

  try {
    // 检查是否是本地创建的临时会话ID，如果是则跳过
    if (newSessionId.startsWith('session_') && newSessionId.length < 40) {
      console.warn('跳过本地临时会话ID:', newSessionId)
      return
    }

    const sessionData = await ApiService.getSession(newSessionId)

    if (sessionData && sessionData.messages) {
      messages.value = sessionData.messages.map((msg: any, index: number) => {
        const parsed = msg.type === 'assistant' ? parseThinkTags(msg.content) : { thinkContent: '', displayContent: msg.content }
        return {
          id: `${msg.type}_${index}`,
          content: parsed.displayContent,
          thinkContent: parsed.thinkContent,
          displayContent: parsed.displayContent,
          type: msg.type === 'user' ? 'human' : msg.type,
          timestamp: msg.timestamp || Date.now(),
          status: 'sent',
          showThink: autoShowThink.value && parsed.thinkContent,
          sourceDocuments: msg.source_documents || []
        }
      })
    } else {
      messages.value = [
        {
          id: '1',
          content: '您好！我是智能旅游助手，可以为您提供四川旅游景点的相关信息。请问有什么可以帮助您的吗？',
          type: 'assistant',
          timestamp: Date.now(),
          status: 'sent',
          showThink: false
        }
      ]
    }

    sessionId.value = newSessionId
    scrollToBottom()
    ElMessage.success('会话切换成功')
  } catch (error: any) {
    console.error('切换会话失败:', error)

    // 如果是404错误，说明会话不存在，从列表中移除
    if (error.response?.status === 404) {
      ElMessage.warning('会话不存在，正在刷新会话列表...')
      await refreshSessions()
    } else {
      ElMessage.error('切换会话失败')
    }
  }
}

// 创建新会话
const createNewSession = async () => {
  try {
    const response = await ApiService.createSession()
    const newSessionId = response.session_id

    messages.value = [
      {
        id: '1',
        content: '您好！我是智能旅游助手，可以为您提供四川旅游景点的相关信息。请问有什么可以帮助您的吗？',
        type: 'assistant',
        timestamp: Date.now(),
        status: 'sent',
        showThink: false
      }
    ]

    sessionId.value = newSessionId
    await refreshSessions()
    ElMessage.success('新会话创建成功')
  } catch (error) {
    console.error('创建新会话失败:', error)
    ElMessage.error('创建新会话失败')
  }
}

// 删除会话
const deleteSession = async (sessionToDelete: string) => {
  if (sessionToDelete === sessionId.value) {
    ElMessage.warning('不能删除当前会话')
    return
  }

  try {
    await ApiService.clearSession(sessionToDelete)
    await refreshSessions()
    ElMessage.success('会话删除成功')
  } catch (error) {
    console.error('删除会话失败:', error)
    ElMessage.error('删除会话失败')
  }
}

// 格式化时间
const formatTime = (timestamp: number) => {
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 自动调整textarea高度
const adjustTextareaHeight = () => {
  if (textareaRef.value) {
    textareaRef.value.style.height = 'auto'
    textareaRef.value.style.height = textareaRef.value.scrollHeight + 'px'
  }
}

// 监听输入内容变化
watch(inputText, () => {
  nextTick(adjustTextareaHeight)
})

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

// 检查系统状态
const checkSystemStatus = async () => {
  try {
    const health = await ApiService.getHealth()
    if (health.status === 'healthy') {
      systemStatus.value = 'connected'
      statusText.value = '系统正常'
    } else {
      systemStatus.value = 'disconnected'
      statusText.value = '系统异常'
    }
  } catch (error) {
    systemStatus.value = 'disconnected'
    statusText.value = '连接失败'
    console.error('系统状态检查失败:', error)
  }
}

// 发送消息
const sendMessage = async () => {
  if (!inputText.value.trim() || isLoading.value) return

  const userMessage: ChatMessage = {
    id: `user_${Date.now()}`,
    content: inputText.value.trim(),
    type: 'user',
    timestamp: Date.now(),
    status: 'sent'
  }

  messages.value.push(userMessage)

  const question = inputText.value.trim()
  inputText.value = ''
  adjustTextareaHeight()

  const loadingMessage: ChatMessage = {
    id: `assistant_${Date.now() + 1}`,
    content: '',
    type: 'assistant',
    timestamp: Date.now(),
    status: 'sending'
  }
  messages.value.push(loadingMessage)

  isLoading.value = true
  scrollToBottom()

  const startTime = Date.now()

  try {
    // 暂时使用非流式API来修复显示问题
    console.log('发送非流式API请求...')
    const response = await ApiService.chat({
      question,
      session_id: sessionId.value || undefined
    })

    console.log('收到API响应:', response)

    // 更新会话ID
    if (response.session_id && response.session_id !== sessionId.value) {
      sessionId.value = response.session_id
    }

    const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
    if (messageIndex === -1) return

    // 解析think标签
    const parsed = parseThinkTags(response.answer || '')

    messages.value[messageIndex] = {
      ...loadingMessage,
      content: parsed.displayContent,
      thinkContent: parsed.thinkContent,
      displayContent: parsed.displayContent,
      status: 'sent',
      showThink: autoShowThink.value && parsed.thinkContent,
      sourceDocuments: response.source_documents || []
    }

    const responseTime = Date.now() - startTime
    lastResponseTime.value = responseTime

    isLoading.value = false
    scrollToBottom()

    // 自动生成会话总结 (每次消息后都生成)
    if (messages.value.length >= 2) {
      try {
        ApiService.generateSessionSummary(sessionId.value).then(() => {
          refreshSessions()
        }).catch(summaryError => {
          console.warn('自动生成会话总结失败:', summaryError)
        })
      } catch (summaryError) {
        console.warn('自动生成会话总结失败:', summaryError)
      }
    }

    /*
    // 原流式API代码 (暂时注释)
    await ApiService.streamChat(
      {
        question,
        session_id: sessionId.value || undefined
      },
      // 处理数据块
      (chunk) => {
        const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
        if (messageIndex === -1) return

        if (chunk.type === 'start') {
          // 更新会话ID
          if (chunk.session_id && chunk.session_id !== sessionId.value) {
            sessionId.value = chunk.session_id
          }
        } else if (chunk.type === 'sources') {
          // 显示来源文档
          messages.value[messageIndex] = {
            ...loadingMessage,
            content: '正在生成答案...',
            status: 'sending',
            sourceDocuments: chunk.sources || []
          }
          scrollToBottom()
        } else if (chunk.type === 'content') {
          // 累积内容
          const currentMessage = messages.value[messageIndex]
          messages.value[messageIndex] = {
            ...currentMessage,
            content: (currentMessage.content || '') + chunk.content,
            status: 'sending'
          }
          scrollToBottom()
        } else if (chunk.type === 'end') {
          // 流式结束
          const responseTime = Date.now() - startTime
          lastResponseTime.value = responseTime

          const finalMessage = messages.value[messageIndex]
          const parsed = parseThinkTags(chunk.full_answer || finalMessage.content)

          messages.value[messageIndex] = {
            ...finalMessage,
            content: parsed.displayContent,
            thinkContent: parsed.thinkContent,
            displayContent: parsed.displayContent,
            status: 'sent',
            showThink: autoShowThink.value && parsed.thinkContent
          }
        }
      },
      // 完成回调
      () => {
        isLoading.value = false
        scrollToBottom()

        // 自动生成会话总结
        if (messages.value.length >= 6 && messages.value.length % 10 === 0) {
          try {
            ApiService.generateSessionSummary(sessionId.value).then(() => {
              refreshSessions()
            }).catch(summaryError => {
              console.warn('自动生成会话总结失败:', summaryError)
            })
          } catch (summaryError) {
            console.warn('自动生成会话总结失败:', summaryError)
          }
        }
      },
      // 错误回调
      (error) => {
        console.error('流式发送消息失败:', error)
        const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
        if (messageIndex !== -1) {
          messages.value[messageIndex] = {
            ...loadingMessage,
            content: '抱歉，发送消息失败。请检查网络连接或稍后重试。',
            status: 'failed'
          }
        }
        isLoading.value = false
        ElMessage.error(error.message || '发送消息失败，请稍后重试')
      }
    )
    */

  } catch (error: any) {
    console.error('发送消息失败:', error)
    const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
    if (messageIndex !== -1) {
      messages.value[messageIndex] = {
        ...loadingMessage,
        content: '抱歉，发送消息失败。请检查网络连接或稍后重试。',
        status: 'failed'
      }
    }
    isLoading.value = false
    ElMessage.error(error.message || '发送消息失败，请稍后重试')
    scrollToBottom()
  }
}

// 组件挂载
onMounted(() => {
  checkSystemStatus()
  refreshSessions()
  setInterval(checkSystemStatus, 30000)
  setInterval(refreshSessions, 60000)
})
</script>

<style scoped>
.modern-chat-app {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f9f9f9;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* 顶部导航栏 */
.app-header {
  height: 60px;
  background: white;
  border-bottom: 1px solid #e5e5e5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.menu-toggle {
  background: none;
  border: none;
  padding: 8px;
  border-radius: 6px;
  cursor: pointer;
  color: #666;
  transition: all 0.2s;
}

.menu-toggle:hover {
  background: #f5f5f5;
  color: #333;
}

.app-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin: 0;
}

.header-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.model-dropdown {
  padding: 8px 12px;
  border: 1px solid #e5e5e5;
  border-radius: 6px;
  background: white;
  font-size: 14px;
  color: #333;
  cursor: pointer;
}

.header-right {
  display: flex;
  align-items: center;
}

.system-status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #666;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-dot.connected {
  background: #22c55e;
}

.status-dot.disconnected {
  background: #ef4444;
}

.status-dot.unknown {
  background: #f59e0b;
}

/* 主体布局 */
.app-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

/* 左侧会话列表面板 */
.sidebar-panel {
  width: 280px;
  background: white;
  border-right: 1px solid #e5e5e5;
  display: flex;
  flex-direction: column;
  transition: margin-left 0.3s ease;
  flex-shrink: 0;
}

.sidebar-panel.collapsed {
  margin-left: -280px;
}

.sidebar-content {
  padding: 16px;
  height: 100%;
  overflow-y: auto;
}

.new-chat-container {
  margin-bottom: 20px;
}

.new-chat-btn {
  width: 100%;
  padding: 12px 16px;
  background: #f5f5f5;
  border: 1px solid #e5e5e5;
  border-radius: 8px;
  color: #333;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
}

.new-chat-btn:hover {
  background: #e5e5e5;
}

.sessions-section h3 {
  font-size: 14px;
  font-weight: 600;
  color: #666;
  margin: 0 0 12px 0;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.refresh-btn {
  background: none;
  border: none;
  padding: 6px;
  border-radius: 4px;
  cursor: pointer;
  color: #666;
  transition: all 0.2s;
}

.refresh-btn:hover {
  background: #f5f5f5;
}

.refresh-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.sessions-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.session-item:hover {
  background: #f8f8f8;
}

.session-item.active {
  background: #f0f0f0;
  border-color: #d1d1d1;
}

.session-icon {
  color: #666;
  flex-shrink: 0;
}

.session-info {
  flex: 1;
  min-width: 0;
}

.session-title {
  font-size: 14px;
  font-weight: 500;
  color: #333;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-summary {
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.session-time {
  font-size: 11px;
  color: #999;
}

.session-delete {
  background: none;
  border: none;
  padding: 6px;
  border-radius: 4px;
  cursor: pointer;
  color: #999;
  opacity: 0;
  transition: all 0.2s;
}

.session-item:hover .session-delete {
  opacity: 1;
}

.session-delete:hover {
  background: #f0f0f0;
  color: #666;
}

/* 中间聊天区域 */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: white;
  min-width: 0;
}

.chat-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.message {
  display: flex;
  flex-direction: column;
  max-width: 80%;
  animation: fadeIn 0.3s ease-in;
}

.message.user {
  align-self: flex-end;
}

.message.assistant {
  align-self: flex-start;
}

.message.loading {
  opacity: 0.7;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-content {
  background: #f8f8f8;
  padding: 12px 16px;
  border-radius: 12px;
  color: #333;
  line-height: 1.5;
}

.message.user .message-content {
  background: #007bff;
  color: white;
}

.message-text {
  word-wrap: break-word;
}

.message-time {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
  padding: 0 12px;
}

.message.user .message-time {
  text-align: right;
}

/* Think标签样式 */
.think-section {
  margin-bottom: 12px;
  border-radius: 8px;
  overflow: hidden;
  background: rgba(0,0,0,0.02);
  border: 1px solid rgba(0,0,0,0.1);
}

.think-header {
  background: rgba(0,0,0,0.05);
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  transition: background-color 0.2s ease;
}

.think-header:hover {
  background: rgba(0,0,0,0.08);
}

.think-toggle {
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.think-content {
  padding: 12px;
  border-top: 1px solid rgba(0,0,0,0.1);
  background: white;
}

.think-content pre {
  margin: 0;
  font-size: 12px;
  line-height: 1.4;
  color: #666;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
}

/* 来源文档 */
.source-documents {
  margin-top: 8px;
}

.source-documents details {
  background: rgba(0, 123, 255, 0.1);
  border: 1px solid rgba(0, 123, 255, 0.2);
  border-radius: 6px;
  padding: 8px 12px;
  cursor: pointer;
}

.source-documents summary {
  font-size: 12px;
  color: #007bff;
  outline: none;
  user-select: none;
}

.source-documents ul {
  margin: 8px 0 0 0;
  padding-left: 20px;
  font-size: 12px;
  color: #666;
}

.source-documents li {
  margin-bottom: 4px;
  line-height: 1.4;
}

/* 加载指示器 */
.loading-indicator {
  padding: 12px;
  display: flex;
  align-items: center;
}

.loading-dots {
  display: flex;
  gap: 4px;
}

.loading-dots span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #999;
  animation: loadingDots 1.4s infinite ease-in-out both;
}

.loading-dots span:nth-child(1) {
  animation-delay: -0.32s;
}

.loading-dots span:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes loadingDots {
  0%, 80%, 100% {
    transform: scale(0);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* 输入区域 */
.input-area {
  padding: 20px;
  border-top: 1px solid #e5e5e5;
  background: #fafafa;
}

.input-container {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  max-width: 800px;
  margin: 0 auto;
}

.message-input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #e5e5e5;
  border-radius: 12px;
  outline: none;
  resize: none;
  font-size: 14px;
  line-height: 1.5;
  font-family: inherit;
  min-height: 20px;
  max-height: 120px;
  transition: border-color 0.2s ease;
}

.message-input:focus {
  border-color: #007bff;
}

.message-input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.send-button {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: none;
  background: #007bff;
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.send-button:hover:not(:disabled) {
  background: #0056b3;
  transform: scale(1.05);
}

.send-button:disabled {
  background: #ccc;
  cursor: not-allowed;
  transform: none;
}

.loading-spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top: 2px solid white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.input-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  font-size: 12px;
  color: #999;
}

/* 右侧信息面板 */
.info-panel {
  width: 280px;
  background: white;
  border-left: 1px solid #e5e5e5;
  flex-shrink: 0;
}

.panel-content {
  padding: 20px;
  height: 100%;
  overflow-y: auto;
}

.panel-section {
  margin-bottom: 24px;
}

.panel-section h3 {
  font-size: 14px;
  font-weight: 600;
  color: #333;
  margin: 0 0 12px 0;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.info-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.info-label {
  font-size: 14px;
  color: #666;
}

.info-value {
  font-size: 14px;
  color: #333;
  font-weight: 500;
}

.connection-status {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #333;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-indicator.connected {
  background: #22c55e;
}

.status-indicator.disconnected {
  background: #ef4444;
}

.settings-items {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.setting-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #333;
  cursor: pointer;
}

.setting-label input[type="checkbox"] {
  margin: 0;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .sidebar-panel {
    width: 240px;
  }

  .info-panel {
    width: 240px;
  }
}

@media (max-width: 768px) {
  .app-header {
    padding: 0 12px;
  }

  .app-title {
    font-size: 16px;
  }

  .sidebar-panel {
    position: absolute;
    left: 0;
    top: 60px;
    bottom: 0;
    z-index: 100;
    box-shadow: 2px 0 8px rgba(0,0,0,0.1);
  }

  .sidebar-panel.collapsed {
    margin-left: -240px;
  }

  .info-panel {
    display: none;
  }

  .message {
    max-width: 90%;
  }
}
</style>