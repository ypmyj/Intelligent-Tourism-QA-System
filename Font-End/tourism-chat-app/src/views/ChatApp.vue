<template>
  <div class="chat-app">
    <el-container>
      <!-- 桌面端侧边栏 -->
      <el-aside width="300px" class="sidebar desktop-sidebar">
        <div class="sidebar-header">
          <h2>智能旅游助手</h2>
          <el-button
            type="primary"
            :icon="Plus"
            circle
            @click="createNewChat"
            title="新建对话"
          />
        </div>

        <div class="sessions-list">
          <div
            v-for="session in sessions"
            :key="session.id"
            class="session-item"
            :class="{ active: currentSessionId === session.id }"
            @click="switchToSession(session.id)"
          >
            <div class="session-content">
              <div class="session-title">{{ session.title }}</div>
              <div class="session-time">{{ formatTime(session.updateTime) }}</div>
            </div>
            <el-dropdown trigger="click" @command="handleSessionCommand">
              <el-button
                type="text"
                :icon="MoreFilled"
                size="small"
                @click.stop
              />
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item :command="{ action: 'delete', id: session.id }">
                    删除对话
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>
      </el-aside>

      <!-- 主聊天区域 -->
      <el-main class="chat-main">
        <div class="chat-container">
          <!-- 聊天头部 -->
          <div class="chat-header">
            <div class="header-left">
              <el-button
                type="text"
                :icon="Menu"
                @click="toggleMobileSidebar"
                class="mobile-menu-btn"
              />
              <div class="header-title">
                <h3>{{ currentSession?.title || '智能旅游问答' }}</h3>
                <el-tag v-if="sendingMessage" type="warning" size="small">AI正在思考...</el-tag>
              </div>
            </div>
            <div class="header-actions">
              <el-button
                type="text"
                :icon="Delete"
                @click="clearChat"
                :disabled="!currentMessages.length"
              >
                清空对话
              </el-button>
            </div>
          </div>

          <!-- 消息列表 -->
          <div class="messages-container" ref="messagesContainer">
            <!-- 欢迎指南 -->
            <WelcomeGuide
              v-if="!currentMessages.length"
              @select-suggestion="handleSuggestionSelect"
            />

            <!-- 打字指示器 -->
            <TypingIndicator v-if="sendingMessage && !hasAiMessage" />

            <MessageItem
              v-for="message in currentMessages"
              :key="message.id"
              :message="message"
              @retry="retrySendMessage"
            />
          </div>

          <!-- 输入区域 -->
          <div class="input-container">
            <InputBox @send="handleSendMessage" :disabled="sendingMessage" />
          </div>
        </div>
      </el-main>
    </el-container>

    <!-- 移动端侧边栏 -->
    <MobileSidebar
      :is-open="mobileSidebarOpen"
      :sessions="sessions"
      :current-session-id="currentSessionId"
      @close="closeMobileSidebar"
      @new-chat="createNewChat"
      @session-select="switchToSession"
      @session-delete="handleDeleteSession"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, computed } from 'vue'
import { Plus, MoreFilled, Delete, ChatDotRound, Menu } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useChatStore } from '@/stores/chat'
import MessageItem from '@/components/Chat/MessageItem.vue'
import InputBox from '@/components/Chat/InputBox.vue'
import MobileSidebar from '@/components/Chat/MobileSidebar.vue'
import WelcomeGuide from '@/components/Chat/WelcomeGuide.vue'
import TypingIndicator from '@/components/Chat/TypingIndicator.vue'

const chatStore = useChatStore()
const messagesContainer = ref<HTMLElement>()

// 移动端侧边栏状态
const mobileSidebarOpen = ref(false)

// 计算属性
const sessions = computed(() => chatStore.sessions)
const currentSession = computed(() => chatStore.currentSession)
const currentSessionId = computed(() => chatStore.currentSessionId)
const currentMessages = computed(() => chatStore.currentMessages)
const sendingMessage = computed(() => chatStore.sendingMessage)

// 检查是否有AI消息（用于控制打字指示器显示）
const hasAiMessage = computed(() => {
  return currentMessages.value.some(msg => msg.type === 'assistant')
})

// 格式化时间
const formatTime = (timestamp: number) => {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))

  if (days === 0) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } else if (days === 1) {
    return '昨天'
  } else if (days < 7) {
    return `${days}天前`
  } else {
    return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  }
}

// 创建新对话
const createNewChat = () => {
  chatStore.createNewSession()
  scrollToBottom()
}

// 切换会话
const switchToSession = (sessionId: string) => {
  chatStore.switchSession(sessionId)
  nextTick(() => {
    scrollToBottom()
  })
}

// 处理会话操作
const handleSessionCommand = (command: { action: string; id: string }) => {
  if (command.action === 'delete') {
    handleDeleteSession(command.id)
  }
}

// 删除会话
const handleDeleteSession = async (sessionId: string) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个对话吗？此操作不可恢复。',
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    await chatStore.removeSession(sessionId)
    ElMessage.success('对话已删除')
  } catch (error) {
    // 用户取消删除
  }
}

// 清空当前对话
const clearChat = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空当前对话吗？',
      '清空确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    chatStore.clearCurrentSession()
    ElMessage.success('对话已清空')
  } catch (error) {
    // 用户取消清空
  }
}

// 处理建议选择
const handleSuggestionSelect = (suggestion: string) => {
  handleSendMessage(suggestion)
}

// 处理发送消息
const handleSendMessage = async (content: string) => {
  await chatStore.sendMessage(content)
  nextTick(() => {
    scrollToBottom()
  })
}

// 重试发送消息
const retrySendMessage = async (messageId: string) => {
  await chatStore.retryMessage(messageId)
  nextTick(() => {
    scrollToBottom()
  })
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 移动端侧边栏控制
const toggleMobileSidebar = () => {
  mobileSidebarOpen.value = !mobileSidebarOpen.value
}

const closeMobileSidebar = () => {
  mobileSidebarOpen.value = false
}

// 初始化
onMounted(() => {
  chatStore.init()
  nextTick(() => {
    scrollToBottom()
  })
})
</script>

<style scoped lang="scss">
.chat-app {
  height: 100vh;
  overflow: hidden;

  .el-container {
    height: 100%;
  }
}

.sidebar {
  background: #f5f7fa;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;

  .sidebar-header {
    padding: 20px;
    border-bottom: 1px solid #e4e7ed;
    display: flex;
    align-items: center;
    justify-content: space-between;

    h2 {
      margin: 0;
      font-size: 18px;
      color: #303133;
      font-weight: 600;
    }
  }

  .sessions-list {
    flex: 1;
    overflow-y: auto;
    padding: 10px;

    .session-item {
      display: flex;
      align-items: center;
      padding: 12px 16px;
      margin-bottom: 8px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.2s;
      background: white;
      border: 1px solid transparent;

      &:hover {
        background: #f0f9ff;
        border-color: #409eff;
      }

      &.active {
        background: #409eff;
        color: white;

        .session-time {
          color: rgba(255, 255, 255, 0.8);
        }
      }

      .session-content {
        flex: 1;
        min-width: 0;

        .session-title {
          font-size: 14px;
          font-weight: 500;
          margin-bottom: 4px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .session-time {
          font-size: 12px;
          color: #909399;
        }
      }
    }
  }
}

.chat-main {
  padding: 0;
  display: flex;
  flex-direction: column;

  .chat-container {
    height: 100%;
    display: flex;
    flex-direction: column;
  }
}

.chat-header {
  padding: 20px 24px;
  border-bottom: 1px solid #e4e7ed;
  background: white;
  display: flex;
  align-items: center;
  justify-content: space-between;

  .header-left {
    display: flex;
    align-items: center;
    gap: 12px;

    .mobile-menu-btn {
      display: none;
      font-size: 18px;
    }
  }

  .header-title {
    display: flex;
    align-items: center;
    gap: 12px;

    h3 {
      margin: 0;
      font-size: 16px;
      color: #303133;
    }
  }
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
  background: #fafbfc;

  .empty-state {
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.input-container {
  padding: 20px 24px;
  border-top: 1px solid #e4e7ed;
  background: white;
}

// 响应式设计
@media (max-width: 768px) {
  .desktop-sidebar {
    display: none;
  }

  .chat-header {
    padding: 16px 20px;

    .header-left .mobile-menu-btn {
      display: block;
    }

    .header-title h3 {
      font-size: 15px;
    }
  }

  .messages-container {
    padding: 16px 20px;
  }

  .input-container {
    padding: 16px 20px;
  }

  .chat-main {
    width: 100%;
  }
}
</style>