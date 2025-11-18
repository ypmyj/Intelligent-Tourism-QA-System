<template>
  <div class="input-box">
    <div class="input-container">
      <el-input
        v-model="inputContent"
        type="textarea"
        :rows="inputRows"
        :placeholder="placeholder"
        :disabled="disabled"
        resize="none"
        @keydown="handleKeydown"
        @input="handleInput"
        class="message-input"
      />

      <div class="input-actions">
        <div class="input-tips">
          <span class="tip-text">{{ inputTip }}</span>
        </div>
        <div class="input-buttons">
          <el-button
            v-if="inputContent.trim()"
            type="text"
            size="small"
            @click="clearInput"
          >
            清空
          </el-button>
          <el-button
            type="primary"
            :icon="Promotion"
            :disabled="!canSend"
            @click="handleSend"
            :loading="disabled"
          >
            发送
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Promotion } from '@element-plus/icons-vue'

interface Props {
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false
})

const emit = defineEmits<{
  send: [content: string]
}>()

const inputContent = ref('')
const inputRows = ref(1)

const placeholder = computed(() => {
  return props.disabled ? 'AI正在思考中...' : '请输入您想了解的旅游信息...'
})

const canSend = computed(() => {
  return inputContent.value.trim().length > 0 && !props.disabled
})

const inputTip = computed(() => {
  if (props.disabled) return '请等待AI回复完成'
  if (inputContent.value.includes('\n')) {
    return 'Shift + Enter 换行，Enter 发送'
  }
  return 'Enter 发送，Shift + Enter 换行'
})

// 处理输入
const handleInput = (value: string) => {
  // 根据内容调整行数
  const lines = value.split('\n').length
  inputRows.value = Math.min(Math.max(lines, 1), 5) // 最多5行
}

// 处理键盘事件
const handleKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Enter') {
    if (event.shiftKey) {
      // Shift + Enter: 换行
      return
    } else {
      // Enter: 发送消息
      event.preventDefault()
      handleSend()
    }
  }
}

// 处理发送
const handleSend = () => {
  if (!canSend.value) return

  const content = inputContent.value.trim()
  if (content) {
    emit('send', content)
    inputContent.value = ''
    inputRows.value = 1
  }
}

// 清空输入
const clearInput = () => {
  inputContent.value = ''
  inputRows.value = 1
}
</script>

<style scoped lang="scss">
.input-box {
  width: 100%;

  .input-container {
    border: 1px solid #dcdfe6;
    border-radius: 8px;
    background: white;
    transition: border-color 0.2s;

    &:focus-within {
      border-color: #409eff;
      box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.1);
    }

    .message-input {
      :deep(.el-textarea__inner) {
        border: none;
        box-shadow: none;
        padding: 16px 20px;
        font-size: 14px;
        line-height: 1.6;
        resize: none;
        min-height: 24px;
        max-height: 120px;

        &:focus {
          box-shadow: none;
        }

        &::placeholder {
          color: #a8abb2;
        }
      }
    }

    .input-actions {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 20px 16px;
      gap: 16px;

      .input-tips {
        flex: 1;

        .tip-text {
          font-size: 12px;
          color: #909399;
        }
      }

      .input-buttons {
        display: flex;
        align-items: center;
        gap: 8px;

        .el-button {
          padding: 6px 16px;
          font-size: 13px;
        }
      }
    }
  }
}

// 响应式设计
@media (max-width: 768px) {
  .input-container {
    .input-actions {
      flex-direction: column;
      align-items: stretch;
      gap: 8px;

      .input-tips {
        text-align: center;
      }

      .input-buttons {
        justify-content: center;
      }
    }
  }
}
</style>