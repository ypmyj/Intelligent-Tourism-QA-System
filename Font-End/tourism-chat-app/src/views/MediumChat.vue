<template>
  <div class="medium-chat">
    <div class="chat-container">
      <!-- 聊天头部 -->
      <div class="chat-header">
        <h2>智能旅游助手</h2>
        <el-button v-if="messages.length > 1" @click="clearMessages" type="text">
          清空对话
        </el-button>
      </div>

      <!-- 消息区域 -->
      <div class="messages-container" ref="messagesContainer">
        <!-- 欢迎指南 -->
        <div v-if="messages.length <= 1" class="welcome-guide">
          <h3>欢迎使用智能旅游助手！</h3>
          <p>我可以为您提供四川省各地的旅游信息查询服务</p>

          <div class="suggestions">
            <h4>您可以这样问我：</h4>
            <div
              v-for="(suggestion, index) in suggestions"
              :key="index"
              class="suggestion-item"
              @click="sendSuggestion(suggestion)"
            >
              {{ suggestion }}
            </div>
          </div>
        </div>

        <!-- 消息列表 -->
        <div v-for="message in messages" :key="message.id" class="message" :class="message.type">
          <div class="message-content">
            <div class="message-text">{{ message.content }}</div>
            <div class="message-time">{{ formatTime(message.timestamp) }}</div>
          </div>
        </div>

        <!-- 加载指示器 -->
        <div v-if="loading" class="message assistant loading">
          <div class="message-content">
            <div class="typing-indicator">
              <span>AI正在思考中</span>
              <el-icon class="is-loading"><Loading /></el-icon>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="input-container">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          placeholder="请输入您的旅游问题..."
          @keydown="handleKeydown"
          :disabled="loading"
        />
        <div class="input-actions">
          <el-button
            type="primary"
            @click="sendMessage"
            :disabled="!inputText.trim() || loading"
            :loading="loading"
          >
            发送
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

interface Message {
  id: number
  content: string
  type: 'user' | 'assistant'
  timestamp: number
}

const inputText = ref('')
const loading = ref(false)
const messagesContainer = ref<HTMLElement>()

const messages = ref<Message[]>([
  {
    id: 1,
    content: '您好！我是智能旅游助手，专门为您提供四川省各地的旅游信息。请问有什么可以帮助您的吗？',
    type: 'assistant',
    timestamp: Date.now()
  }
])

const suggestions = ref([
  '九寨沟最佳旅游季节是什么时候？',
  '成都有哪些必去的景点？',
  '峨眉山的门票价格是多少？',
  '推荐一条成都三日游路线'
])

// 格式化时间
const formatTime = (timestamp: number) => {
  return new Date(timestamp).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 发送建议
const sendSuggestion = (suggestion: string) => {
  inputText.value = suggestion
  sendMessage()
}

// 处理键盘事件
const handleKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    sendMessage()
  }
}

// 发送消息
const sendMessage = async () => {
  if (!inputText.value.trim() || loading.value) return

  const userMessage: Message = {
    id: Date.now(),
    content: inputText.value.trim(),
    type: 'user',
    timestamp: Date.now()
  }

  messages.value.push(userMessage)
  const question = userMessage.content
  inputText.value = ''

  await nextTick()
  scrollToBottom()

  loading.value = true

  try {
    // 调用后端API
    const response = await fetch('http://localhost:8000/qa', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question: question,
        session_id: 'demo-session'
      })
    })

    if (!response.ok) {
      throw new Error('网络请求失败')
    }

    const data = await response.json()

    const aiMessage: Message = {
      id: Date.now() + 1,
      content: data.answer || '抱歉，我暂时无法回答这个问题。',
      type: 'assistant',
      timestamp: Date.now()
    }

    messages.value.push(aiMessage)

  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败，请检查网络连接或稍后重试')

    const errorMessage: Message = {
      id: Date.now() + 1,
      content: '抱歉，网络连接失败，请稍后重试。',
      type: 'assistant',
      timestamp: Date.now()
    }

    messages.value.push(errorMessage)
  } finally {
    loading.value = false
    await nextTick()
    scrollToBottom()
  }
}

// 清空消息
const clearMessages = () => {
  messages.value = [
    {
      id: Date.now(),
      content: '您好！我是智能旅游助手，专门为您提供四川省各地的旅游信息。请问有什么可以帮助您的吗？',
      type: 'assistant',
      timestamp: Date.now()
    }
  ]
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}
</script>

<style scoped>
.medium-chat {
  height: 100vh;
  padding: 20px;
  background: #fafbfc;
}

.chat-container {
  max-width: 800px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.chat-header {
  padding: 20px 24px;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: white;

  h2 {
    margin: 0;
    color: #303133;
    font-size: 18px;
  }
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
  background: #fafbfc;
}

.welcome-guide {
  text-align: center;
  padding: 40px 20px;
  max-width: 500px;
  margin: 0 auto;

  h3 {
    color: #303133;
    margin-bottom: 16px;
  }

  p {
    color: #606266;
    margin-bottom: 32px;
    line-height: 1.6;
  }

  .suggestions {
    text-align: left;

    h4 {
      font-size: 14px;
      color: #303133;
      margin-bottom: 16px;
      text-align: center;
    }

    .suggestion-item {
      padding: 12px 16px;
      margin-bottom: 8px;
      background: white;
      border: 1px solid #e4e7ed;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.2s;
      color: #606266;

      &:hover {
        background: #409eff;
        color: white;
        border-color: #409eff;
        transform: translateY(-1px);
      }
    }
  }
}

.message {
  display: flex;
  margin-bottom: 20px;

  &.user {
    justify-content: flex-end;

    .message-content {
      background: #409eff;
      color: white;
      border-radius: 18px 4px 18px 18px;
    }
  }

  &.assistant {
    justify-content: flex-start;

    .message-content {
      background: white;
      color: #303133;
      border: 1px solid #e4e7ed;
      border-radius: 4px 18px 18px 18px;
    }
  }

  &.loading {
    .message-content {
      background: white;
      border: 1px solid #e4e7ed;
      border-radius: 4px 18px 18px 18px;
    }
  }
}

.message-content {
  max-width: 70%;
  padding: 12px 16px;

  .message-text {
    line-height: 1.5;
    word-wrap: break-word;
  }

  .message-time {
    font-size: 12px;
    opacity: 0.7;
    margin-top: 4px;
  }

  .typing-indicator {
    display: flex;
    align-items: center;
    gap: 8px;
    color: #909399;
    font-style: italic;

    .el-icon {
      font-size: 14px;
    }
  }
}

.input-container {
  padding: 20px 24px;
  border-top: 1px solid #e4e7ed;
  background: white;

  .input-actions {
    margin-top: 12px;
    text-align: right;
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .medium-chat {
    padding: 0;
  }

  .chat-container {
    border-radius: 0;
    height: 100vh;
  }

  .chat-header,
  .messages-container,
  .input-container {
    padding-left: 16px;
    padding-right: 16px;
  }

  .message-content {
    max-width: 85%;
  }
}
</style>