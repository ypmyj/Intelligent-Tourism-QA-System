<template>
  <div class="simple-chat-working">
    <div class="chat-header">
      <div class="header-left">
        <h1>智能旅游问答系统</h1>
        <div class="system-status">
          <span :class="['status-indicator', systemStatus]"></span>
          <span>{{ statusText }}</span>
        </div>
      </div>
      <div class="header-right">
        <el-button @click="createNewSession" size="small" type="primary">
          + 新建会话
        </el-button>
        <el-button @click="refreshSessions" size="small" :loading="isRefreshingSessions">
          刷新
        </el-button>
      </div>
    </div>

    <div class="main-container">
      <!-- 左侧会话列表 -->
      <div class="sidebar">
        <div class="sidebar-header">
          <h3>会话列表</h3>
          <span class="session-count">({{ availableSessions.length }})</span>
        </div>
        <div class="session-list">
          <div
            v-for="session in availableSessions"
            :key="session"
            :class="['session-item', { active: session === sessionId }]"
            @click="onSessionChange(session)"
          >
            <div class="session-info">
              <div class="session-name">{{ getSessionDisplayName(session) }}</div>
              <div class="session-id">{{ session }}</div>
            </div>
            <div v-if="session === sessionId" class="current-indicator">●</div>
          </div>
        </div>
      </div>

      <!-- 右侧聊天区域 -->
      <div class="chat-box">
      <div class="messages" ref="messagesContainer">
        <div
          v-for="message in messages"
          :key="message.id"
          :class="['message', message.type, { 'loading': message.status === 'sending' }]"
        >
          <div class="message-avatar">
            <div v-if="message.type === 'user'" class="user-avatar">👤</div>
            <div v-else class="assistant-avatar">🤖</div>
          </div>
          <div class="message-content">
            <div class="message-text">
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
              <div v-html="formatMessage(message.displayContent || message.content)"></div>
            </div>
            <div class="message-time">{{ formatTime(message.timestamp) }}</div>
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
          <div v-if="message.status === 'sending'" class="loading-dots">
            <span></span>
            <span></span>
            <span></span>
          </div>
        </div>
      </div>

      <div class="input-area">
        <div class="input-container">
          <textarea
            v-model="inputText"
            placeholder="请输入您的问题..."
            @keydown.enter.exact.prevent="sendMessage"
            @keydown.enter.shift.exact="inputText += '\n'"
            :disabled="isLoading"
            rows="1"
            ref="textareaRef"
          ></textarea>
          <button
            @click="sendMessage"
            :disabled="!inputText.trim() || isLoading"
            class="send-button"
          >
            <span v-if="!isLoading">发送</span>
            <span v-else class="loading-spinner"></span>
          </button>
        </div>
        <div class="input-tips">
          💡 提示：按 Enter 发送，Shift+Enter 换行
        </div>
      </div>
      </div>
    </div>

    <div class="info-panel">
      <div class="connection-info">
        <h3>系统信息</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="label">前端:</span>
            <span class="value">http://localhost:5174</span>
          </div>
          <div class="info-item">
            <span class="label">后端:</span>
            <span class="value">http://localhost:8003</span>
          </div>
          <div class="info-item">
            <span class="label">会话ID:</span>
            <span class="value">{{ sessionId }}</span>
          </div>
          <div class="info-item">
            <span class="label">消息数:</span>
            <span class="value">{{ messages.length }}</span>
          </div>
          <div class="info-item">
            <span class="label">响应时间:</span>
            <span class="value">{{ lastResponseTime }}ms</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import ApiService from '@/api'
import type { ChatMessage, ChatResponse } from '@/types'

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
const sessionId = ref(`session_${Date.now()}`)
const systemStatus = ref<'connected' | 'disconnected' | 'unknown'>('unknown')
const statusText = ref('检测系统状态中...')
const lastResponseTime = ref(0)
const messagesContainer = ref<HTMLElement>()
const textareaRef = ref<HTMLTextAreaElement>()
const availableSessions = ref<string[]>([])
const isRefreshingSessions = ref(false)

// 处理think标签，分离思考内容和实际回答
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

// 刷新会话列表
const refreshSessions = async () => {
  if (isRefreshingSessions.value) return

  isRefreshingSessions.value = true
  try {
    const response = await ApiService.listSessions()
    availableSessions.value = response.sessions || []

    // 确保当前会话在列表中
    if (!availableSessions.value.includes(sessionId.value)) {
      availableSessions.value.unshift(sessionId.value)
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
    // 获取新会话的历史记录
    const sessionData = await ApiService.getSession(newSessionId)

    // 清空当前消息，添加新会话的历史记录
    if (sessionData && sessionData.chat_history) {
      messages.value = sessionData.chat_history.map((msg: any, index: number) => {
        const parsed = msg.type === 'assistant' ? parseThinkTags(msg.content) : { thinkContent: '', displayContent: msg.content }
        return {
          id: `${msg.type}_${index}`,
          content: parsed.displayContent,
          thinkContent: parsed.thinkContent,
          displayContent: parsed.displayContent,
          type: msg.type,
          timestamp: msg.timestamp || Date.now(),
          status: 'sent',
          showThink: false,
          sourceDocuments: msg.source_documents || []
        }
      })
    } else {
      // 如果没有历史记录，重新初始化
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
  } catch (error) {
    console.error('切换会话失败:', error)
    ElMessage.error('切换会话失败')
  }
}

// 创建新会话
const createNewSession = async () => {
  try {
    const response = await ApiService.createSession()
    const newSessionId = response.session_id

    // 重置消息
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

    // 刷新会话列表
    await refreshSessions()

    ElMessage.success('新会话创建成功')
  } catch (error) {
    console.error('创建新会话失败:', error)
    ElMessage.error('创建新会话失败')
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

  // 添加用户消息
  messages.value.push(userMessage)

  // 清空输入框
  const question = inputText.value.trim()
  inputText.value = ''
  adjustTextareaHeight()

  // 创建加载中的助手消息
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
    // 调用API
    const response: ChatResponse = await ApiService.chat({
      question,
      session_id: sessionId.value
    })

    const responseTime = Date.now() - startTime
    lastResponseTime.value = responseTime

    // 更新助手消息
    const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
    if (messageIndex !== -1) {
      // 解析think标签
      const parsed = parseThinkTags(response.answer)

      messages.value[messageIndex] = {
        ...loadingMessage,
        content: parsed.displayContent,
        thinkContent: parsed.thinkContent,
        displayContent: parsed.displayContent,
        status: 'sent',
        showThink: false,
        sourceDocuments: response.source_documents || []
      }
    }

    // 更新会话ID
    if (response.session_id && response.session_id !== sessionId.value) {
      sessionId.value = response.session_id
    }

    scrollToBottom()

  } catch (error: any) {
    console.error('发送消息失败:', error)

    // 更新消息状态为失败
    const messageIndex = messages.value.findIndex(m => m.id === loadingMessage.id)
    if (messageIndex !== -1) {
      messages.value[messageIndex] = {
        ...loadingMessage,
        content: '抱歉，发送消息失败。请检查网络连接或稍后重试。',
        status: 'failed'
      }
    }

    ElMessage.error(error.message || '发送消息失败，请稍后重试')
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

// 组件挂载时检查系统状态
onMounted(() => {
  checkSystemStatus()
  refreshSessions()
  // 定期检查系统状态
  setInterval(checkSystemStatus, 30000) // 每30秒检查一次
  // 定期刷新会话列表
  setInterval(refreshSessions, 60000) // 每60秒刷新一次会话列表
})
</script>

<style scoped>
.simple-chat-working {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
  background: #f5f7fa;
  min-height: 100vh;
}

/* 头部样式 */
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.header-left {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.chat-header h1 {
  margin: 0;
  color: #2c3e50;
  font-size: 28px;
  font-weight: 600;
}

/* 主容器布局 */
.main-container {
  display: flex;
  gap: 20px;
  height: 600px;
}

/* 侧边栏样式 */
.sidebar {
  width: 420px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-header {
  padding: 16px 20px;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f8f9fa;
}

.sidebar-header h3 {
  margin: 0;
  color: #2c3e50;
  font-size: 16px;
  font-weight: 600;
}

.session-count {
  font-size: 14px;
  color: #666;
  background: #e9ecef;
  padding: 2px 8px;
  border-radius: 12px;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.session-list::-webkit-scrollbar {
  width: 6px;
}

.session-list::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.session-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.session-item {
  padding: 16px 20px;
  margin-bottom: 6px;
  border-radius: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  min-height: 60px;
}

.session-item:hover {
  background: #f8f9fa;
  border-color: #e9ecef;
}

.session-item.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-color: #667eea;
}

.session-item.active .session-name,
.session-item.active .session-id {
  color: white;
}

.session-item.active .session-id {
  opacity: 0.8;
}

.session-info {
  flex: 1;
  min-width: 0;
}

.session-name {
  font-size: 16px;
  font-weight: 500;
  color: #2c3e50;
  margin-bottom: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-id {
  font-size: 13px;
  color: #666;
  font-family: 'Monaco', 'Menlo', monospace;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.current-indicator {
  font-size: 16px;
  color: #667eea;
  animation: pulse 2s infinite;
}

.session-item.active .current-indicator {
  color: white;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.system-status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #666;
}

.status-indicator {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

.status-indicator.connected {
  background: #52c41a;
  box-shadow: 0 0 0 2px rgba(82, 196, 26, 0.2);
}

.status-indicator.disconnected {
  background: #ff4d4f;
  box-shadow: 0 0 0 2px rgba(255, 77, 79, 0.2);
}

.status-indicator.unknown {
  background: #faad14;
  box-shadow: 0 0 0 2px rgba(250, 173, 20, 0.2);
}

/* 聊天框样式 */
.chat-box {
  flex: 1;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 20px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.messages::-webkit-scrollbar {
  width: 6px;
}

.messages::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.messages::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.messages::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* 消息样式 */
.message {
  display: flex;
  gap: 12px;
  max-width: 80%;
  animation: fadeIn 0.3s ease-in;
}

.message.user {
  align-self: flex-end;
  flex-direction: row-reverse;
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

.message-avatar {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
}

.user-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.assistant-avatar {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.message-content {
  flex: 1;
  min-width: 0;
}

.message-text {
  background: #f8f9fa;
  padding: 12px 16px;
  border-radius: 18px;
  color: #333;
  line-height: 1.5;
  word-wrap: break-word;
}

.message.user .message-text {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.message-time {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
  padding: 0 12px;
}

.source-documents {
  margin-top: 8px;
  padding: 0 12px;
}

.source-documents details {
  background: #f0f7ff;
  border: 1px solid #d4e4ff;
  border-radius: 8px;
  padding: 8px 12px;
  cursor: pointer;
}

.source-documents summary {
  font-size: 12px;
  color: #666;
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

/* Think标签样式 */
.think-section {
  margin-bottom: 12px;
  border-radius: 8px;
  overflow: hidden;
  background: #f8f9fa;
  border: 1px solid #e9ecef;
}

.think-header {
  background: #e9ecef;
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  transition: background-color 0.2s ease;
}

.think-header:hover {
  background: #dee2e6;
}

.think-toggle {
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.think-content {
  padding: 12px;
  border-top: 1px solid #e9ecef;
  background: #fff;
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

/* 加载动画 */
.loading-dots {
  display: flex;
  gap: 4px;
  padding: 12px 16px;
}

.loading-dots span {
  width: 8px;
  height: 8px;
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

/* 输入区域样式 */
.input-area {
  padding: 20px;
  border-top: 1px solid #e8e8e8;
  background: #fafbfc;
}

.input-container {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

textarea {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e8e8e8;
  border-radius: 24px;
  outline: none;
  resize: none;
  font-size: 14px;
  line-height: 1.5;
  font-family: inherit;
  min-height: 20px;
  max-height: 120px;
  transition: border-color 0.2s ease;
}

textarea:focus {
  border-color: #667eea;
}

textarea:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.send-button {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.send-button:hover:not(:disabled) {
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.send-button:disabled {
  background: #ccc;
  cursor: not-allowed;
  transform: none;
}

.loading-spinner {
  width: 20px;
  height: 20px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top: 2px solid white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.input-tips {
  margin-top: 8px;
  font-size: 12px;
  color: #999;
  text-align: center;
}

/* 信息面板样式 */
.info-panel {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  padding: 20px;
}

.connection-info h3 {
  margin: 0 0 16px 0;
  color: #2c3e50;
  font-size: 18px;
  font-weight: 600;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 12px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
  border-left: 4px solid #667eea;
}

.info-item .label {
  font-weight: 500;
  color: #666;
}

.info-item .value {
  font-family: 'Monaco', 'Menlo', monospace;
  font-size: 13px;
  color: #333;
  background: white;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #e8e8e8;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .simple-chat-working {
    padding: 10px;
  }

  .chat-header {
    flex-direction: column;
    gap: 12px;
    text-align: center;
  }

  .chat-header h1 {
    font-size: 24px;
  }

  .main-container {
    flex-direction: column;
    height: auto;
    gap: 12px;
  }

  .sidebar {
    width: 100%;
    height: 200px;
  }

  .chat-box {
    height: 500px;
  }

  .message {
    max-width: 90%;
  }

  .info-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 1024px) {
  .sidebar {
    width: 320px;
  }
}
</style>