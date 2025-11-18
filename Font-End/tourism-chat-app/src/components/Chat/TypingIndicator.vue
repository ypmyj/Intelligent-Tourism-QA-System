<template>
  <div class="typing-indicator">
    <div class="typing-content">
      <div class="typing-avatar">
        <el-avatar :icon="Robot" />
      </div>
      <div class="typing-dots">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
      <div class="typing-text">AI正在思考中...</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Robot } from '@element-plus/icons-vue'
</script>

<style scoped lang="scss">
.typing-indicator {
  display: flex;
  margin-bottom: 24px;
  max-width: 100%;
}

.typing-content {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-left: 12px;
}

.typing-avatar {
  flex-shrink: 0;

  .el-avatar {
    background: #f0f0f0;
    border: 1px solid #e0e0e0;
  }
}

.typing-dots {
  display: flex;
  gap: 4px;
  padding: 12px 16px;
  background: white;
  border: 1px solid #e4e7ed;
  border-radius: 4px 18px 18px 18px;

  .typing-dot {
    width: 8px;
    height: 8px;
    background: #409eff;
    border-radius: 50%;
    animation: typing 1.4s infinite ease-in-out;

    &:nth-child(1) {
      animation-delay: -0.32s;
    }

    &:nth-child(2) {
      animation-delay: -0.16s;
    }

    &:nth-child(3) {
      animation-delay: 0;
    }
  }
}

.typing-text {
  font-size: 14px;
  color: #909399;
  font-style: italic;
}

@keyframes typing {
  0%, 80%, 100% {
    transform: scale(0.8);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

// 响应式设计
@media (max-width: 768px) {
  .typing-dots {
    padding: 10px 14px;

    .typing-dot {
      width: 6px;
      height: 6px;
    }
  }

  .typing-text {
    font-size: 13px;
  }
}
</style>