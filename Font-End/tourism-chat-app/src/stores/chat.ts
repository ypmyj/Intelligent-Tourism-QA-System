import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { v4 as uuidv4 } from 'uuid'
import type { ChatMessage, ChatSession, ChatRequest, ChatResponse } from '@/types'
import { sendChatMessage, getSessionHistory, deleteSession } from '@/api/chat'

export const useChatStore = defineStore('chat', () => {
  // 当前会话
  const currentSession = ref<ChatSession | null>(null)

  // 所有会话列表
  const sessions = ref<ChatSession[]>([])

  // 当前会话ID
  const currentSessionId = ref<string>('')

  // 加载状态
  const loading = ref(false)

  // 是否有新的消息正在发送
  const sendingMessage = ref(false)

  // 获取当前会话的消息列表
  const currentMessages = computed(() => {
    return currentSession.value?.messages || []
  })

  // 创建新会话
  const createNewSession = () => {
    const sessionId = uuidv4()
    const newSession: ChatSession = {
      id: sessionId,
      title: '新的对话',
      messages: [],
      createTime: Date.now(),
      updateTime: Date.now()
    }

    sessions.value.unshift(newSession)
    currentSession.value = newSession
    currentSessionId.value = sessionId

    return sessionId
  }

  // 切换会话
  const switchSession = (sessionId: string) => {
    const session = sessions.value.find(s => s.id === sessionId)
    if (session) {
      currentSession.value = session
      currentSessionId.value = sessionId
    }
  }

  // 删除会话
  const removeSession = async (sessionId: string) => {
    try {
      await deleteSession(sessionId)
      const index = sessions.value.findIndex(s => s.id === sessionId)
      if (index > -1) {
        sessions.value.splice(index, 1)

        // 如果删除的是当前会话，创建新会话
        if (currentSessionId.value === sessionId) {
          createNewSession()
        }
      }
    } catch (error) {
      console.error('删除会话失败:', error)
    }
  }

  // 更新会话标题
  const updateSessionTitle = (sessionId: string, firstMessage: string) => {
    const session = sessions.value.find(s => s.id === sessionId)
    if (session && session.title === '新的对话') {
      // 取前20个字符作为标题
      session.title = firstMessage.slice(0, 20) + (firstMessage.length > 20 ? '...' : '')
    }
  }

  // 发送消息
  const sendMessage = async (content: string) => {
    if (!content.trim() || sendingMessage.value) return

    // 如果没有当前会话，创建新会话
    if (!currentSession.value) {
      createNewSession()
    }

    const sessionId = currentSessionId.value

    // 创建用户消息
    const userMessage: ChatMessage = {
      id: uuidv4(),
      content: content.trim(),
      type: 'user',
      timestamp: Date.now(),
      status: 'sent'
    }

    // 添加到当前会话
    currentSession.value!.messages.push(userMessage)

    // 更新会话标题
    updateSessionTitle(sessionId, content)

    // 创建AI消息占位符
    const aiMessage: ChatMessage = {
      id: uuidv4(),
      content: '',
      type: 'assistant',
      timestamp: Date.now(),
      status: 'sending'
    }

    currentSession.value!.messages.push(aiMessage)

    sendingMessage.value = true

    try {
      const response: ChatResponse = await sendChatMessage({
        question: content,
        session_id: sessionId
      })

      // 更新AI消息内容
      aiMessage.content = response.answer
      aiMessage.status = 'sent'
      aiMessage.attractionInfo = response.attraction_info
      aiMessage.sourceDocuments = response.source_documents

      // 更新会话时间
      currentSession.value!.updateTime = Date.now()

    } catch (error) {
      console.error('发送消息失败:', error)
      aiMessage.status = 'failed'
      aiMessage.content = '抱歉，发送消息失败，请稍后重试。'
    } finally {
      sendingMessage.value = false
    }
  }

  // 重试发送消息
  const retryMessage = async (messageId: string) => {
    const message = currentSession.value?.messages.find(m => m.id === messageId)
    if (message && message.type === 'user') {
      // 删除失败的AI回复
      const messageIndex = currentSession.value!.messages.findIndex(m => m.id === messageId)
      if (messageIndex > -1 && messageIndex < currentSession.value!.messages.length - 1) {
        const nextMessage = currentSession.value!.messages[messageIndex + 1]
        if (nextMessage.type === 'assistant' && nextMessage.status === 'failed') {
          currentSession.value!.messages.splice(messageIndex + 1, 1)
        }
      }

      // 重新发送消息
      await sendMessage(message.content)
    }
  }

  // 清空当前会话
  const clearCurrentSession = () => {
    if (currentSession.value) {
      currentSession.value.messages = []
      currentSession.value.updateTime = Date.now()
    }
  }

  // 初始化 - 创建第一个会话
  const init = () => {
    if (sessions.value.length === 0) {
      createNewSession()
    } else {
      switchSession(sessions.value[0].id)
    }
  }

  return {
    currentSession,
    sessions,
    currentSessionId,
    loading,
    sendingMessage,
    currentMessages,
    createNewSession,
    switchSession,
    removeSession,
    sendMessage,
    retryMessage,
    clearCurrentSession,
    init
  }
})