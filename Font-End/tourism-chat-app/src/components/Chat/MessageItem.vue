<template>
  <div class="message-item" :class="message.type">
    <div class="message-avatar">
      <el-avatar v-if="message.type === 'user'" :icon="User" />
      <el-avatar v-else :icon="Robot" />
    </div>

    <div class="message-content">
      <div class="message-header">
        <span class="message-sender">
          {{ message.type === 'user' ? '我' : '旅游助手' }}
        </span>
        <span class="message-time">{{ formatTime(message.timestamp) }}</span>
      </div>

      <div class="message-body">
        <!-- 发送中状态 -->
        <div v-if="message.status === 'sending'" class="sending-indicator">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>正在输入...</span>
        </div>

        <!-- 发送失败状态 -->
        <div v-else-if="message.status === 'failed'" class="failed-message">
          <div class="message-text">{{ message.content }}</div>
          <el-button type="text" size="small" @click="$emit('retry', message.id)">
            <el-icon><Refresh /></el-icon>
            重试
          </el-button>
        </div>

        <!-- 正常消息 -->
        <div v-else class="message-text" v-html="formattedContent"></div>

        <!-- 景点信息卡片 -->
        <AttractionCard
          v-if="message.attractionInfo"
          :attraction="message.attractionInfo"
          class="attraction-card"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { User, Robot, Loading, Refresh } from '@element-plus/icons-vue'
import type { ChatMessage } from '@/types'
import AttractionCard from './AttractionCard.vue'

interface Props {
  message: ChatMessage
}

const props = defineProps<Props>()
defineEmits<{
  retry: [id: string]
}>()

// 格式化消息内容（支持Markdown）
const formattedContent = computed(() => {
  if (!props.message.content) return ''

  let content = props.message.content

  // 简单的Markdown解析
  // **粗体**
  content = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
  // *斜体*
  content = content.replace(/\*(.*?)\*/g, '<em>$1</em>')
  // `代码`
  content = content.replace(/`(.*?)`/g, '<code class="inline-code">$1</code>')
  // 换行
  content = content.replace(/\n/g, '<br>')

  return content
})

// 格式化时间
const formatTime = (timestamp: number) => {
  return new Date(timestamp).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped lang="scss">
.message-item {
  display: flex;
  margin-bottom: 24px;
  max-width: 100%;

  &.user {
    flex-direction: row-reverse;

    .message-content {
      align-items: flex-end;
      margin-right: 12px;

      .message-header {
        justify-content: flex-end;
      }

      .message-body {
        .message-text,
        .failed-message {
          background: #409eff;
          color: white;
          border-radius: 18px 4px 18px 18px;

          .inline-code {
            background: rgba(255, 255, 255, 0.2);
            color: white;
          }
        }

        .failed-message {
          background: #f56c6c;
          display: flex;
          flex-direction: column;
          align-items: flex-end;
          gap: 8px;
        }
      }
    }

    .message-avatar {
      margin-left: 12px;
      margin-right: 0;
    }
  }

  &.assistant {
    .message-content {
      margin-left: 12px;
    }

    .message-avatar {
      margin-right: 12px;
      margin-left: 0;
    }
  }
}

.message-avatar {
  flex-shrink: 0;
  width: 40px;
  height: 40px;

  .el-avatar {
    background: #f0f0f0;
    border: 1px solid #e0e0e0;
  }
}

.message-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #909399;

  .message-sender {
    font-weight: 500;
  }
}

.message-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.message-text,
.sending-indicator,
.failed-message {
  max-width: 600px;
  padding: 12px 16px;
  border-radius: 4px 18px 18px 18px;
  background: white;
  border: 1px solid #e4e7ed;
  word-wrap: break-word;
  line-height: 1.6;

  :deep(.inline-code) {
    background: #f5f5f5;
    padding: 2px 4px;
    border-radius: 4px;
    font-family: 'Monaco', 'Menlo', monospace;
    font-size: 0.9em;
  }
}

.sending-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #909399;
  font-style: italic;

  .el-icon {
    font-size: 14px;
  }
}

.failed-message {
  .message-text {
    margin-bottom: 8px;
  }

  .el-button {
    color: white;

    &:hover {
      background: rgba(255, 255, 255, 0.1);
    }
  }
}

.attraction-card {
  max-width: 600px;
}

// 响应式设计
@media (max-width: 768px) {
  .message-text,
  .sending-indicator,
  .failed-message,
  .attraction-card {
    max-width: calc(100vw - 100px);
  }
}
</style>