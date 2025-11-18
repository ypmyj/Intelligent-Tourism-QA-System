<template>
  <div class="mobile-sidebar" :class="{ 'mobile-open': isOpen }">
    <div class="sidebar-overlay" @click="$emit('close')"></div>
    <div class="sidebar-content">
      <div class="sidebar-header">
        <h2>智能旅游助手</h2>
        <el-button
          type="text"
          :icon="Close"
          @click="$emit('close')"
          class="close-btn"
        />
      </div>

      <div class="sessions-list">
        <div
          v-for="session in sessions"
          :key="session.id"
          class="session-item"
          :class="{ active: currentSessionId === session.id }"
          @click="handleSessionClick(session.id)"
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

      <div class="sidebar-footer">
        <el-button
          type="primary"
          :icon="Plus"
          @click="handleNewChat"
          class="new-chat-btn"
          style="width: 100%"
        >
          新建对话
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Close, Plus, MoreFilled } from '@element-plus/icons-vue'

interface Props {
  isOpen: boolean
  sessions: any[]
  currentSessionId: string
}

const props = defineProps<Props>()
const emit = defineEmits<{
  close: []
  'new-chat': []
  'session-select': [id: string]
  'session-delete': [id: string]
}>()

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

// 处理会话点击
const handleSessionClick = (sessionId: string) => {
  emit('session-select', sessionId)
  emit('close')
}

// 处理会话操作
const handleSessionCommand = (command: { action: string; id: string }) => {
  if (command.action === 'delete') {
    emit('session-delete', command.id)
  }
}

// 处理新建对话
const handleNewChat = () => {
  emit('new-chat')
  emit('close')
}
</script>

<style scoped lang="scss">
.mobile-sidebar {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  z-index: 1000;
  display: none;

  &.mobile-open {
    display: block;
  }
}

.sidebar-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(2px);
}

.sidebar-content {
  position: absolute;
  top: 0;
  left: 0;
  width: 280px;
  height: 100%;
  background: #f5f7fa;
  display: flex;
  flex-direction: column;
  transform: translateX(-100%);
  transition: transform 0.3s ease;
}

.mobile-open .sidebar-content {
  transform: translateX(0);
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid #e4e7ed;
  background: white;
  display: flex;
  align-items: center;
  justify-content: space-between;

  h2 {
    margin: 0;
    font-size: 18px;
    color: #303133;
    font-weight: 600;
  }

  .close-btn {
    font-size: 18px;
    color: #909399;
  }
}

.sessions-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  background: #f5f7fa;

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

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #e4e7ed;
  background: white;

  .new-chat-btn {
    height: 44px;
    font-size: 16px;
  }
}
</style>