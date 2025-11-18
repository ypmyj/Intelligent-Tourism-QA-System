<template>
  <div class="welcome-guide">
    <div class="guide-content">
      <div class="guide-icon">
        <el-icon size="60" color="#409eff"><ChatDotRound /></el-icon>
      </div>
      <h2>智能旅游助手</h2>
      <p class="guide-description">
        我是您的专属旅游助手，可以为您提供四川省各地的旅游信息、景点推荐、路线规划等服务。
      </p>

      <div class="guide-features">
        <div class="feature-item">
          <el-icon><LocationInformation /></el-icon>
          <span>景点信息查询</span>
        </div>
        <div class="feature-item">
          <el-icon><MapLocation /></el-icon>
          <span>旅游路线规划</span>
        </div>
        <div class="feature-item">
          <el-icon><Clock /></el-icon>
          <span>开放时间咨询</span>
        </div>
        <div class="feature-item">
          <el-icon><Tickets /></el-icon>
          <span>门票价格查询</span>
        </div>
      </div>

      <div class="guide-suggestions">
        <h4>您可以这样问我：</h4>
        <div class="suggestion-list">
          <div
            v-for="(suggestion, index) in suggestions"
            :key="index"
            class="suggestion-item"
            @click="$emit('select-suggestion', suggestion)"
          >
            {{ suggestion }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ChatDotRound, LocationInformation, MapLocation, Clock, Tickets } from '@element-plus/icons-vue'

defineEmits<{
  'select-suggestion': [text: string]
}>()

const suggestions = ref([
  '九寨沟最佳旅游季节是什么时候？',
  '成都有哪些必去的景点？',
  '峨眉山的门票价格是多少？',
  '四川有哪些世界文化遗产？',
  '推荐一条成都三日游路线'
])
</script>

<style scoped lang="scss">
.welcome-guide {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
  padding: 40px 20px;
}

.guide-content {
  text-align: center;
  max-width: 500px;
  width: 100%;

  .guide-icon {
    margin-bottom: 20px;
  }

  h2 {
    font-size: 28px;
    color: #303133;
    margin-bottom: 16px;
    font-weight: 600;
  }

  .guide-description {
    font-size: 16px;
    color: #606266;
    line-height: 1.6;
    margin-bottom: 32px;
  }
}

.guide-features {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 32px;

  .feature-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 16px;
    background: #f8f9fa;
    border-radius: 8px;
    transition: all 0.2s;

    &:hover {
      background: #e6f7ff;
      transform: translateY(-2px);
    }

    .el-icon {
      font-size: 24px;
      color: #409eff;
    }

    span {
      font-size: 14px;
      color: #303133;
      font-weight: 500;
    }
  }
}

.guide-suggestions {
  text-align: left;

  h4 {
    font-size: 16px;
    color: #303133;
    margin-bottom: 16px;
    text-align: center;
  }

  .suggestion-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .suggestion-item {
    padding: 12px 16px;
    background: white;
    border: 1px solid #e4e7ed;
    border-radius: 8px;
    font-size: 14px;
    color: #606266;
    cursor: pointer;
    transition: all 0.2s;

    &:hover {
      background: #409eff;
      color: white;
      border-color: #409eff;
      transform: translateX(4px);
    }
  }
}

// 响应式设计
@media (max-width: 768px) {
  .welcome-guide {
    padding: 20px 16px;
    min-height: 300px;
  }

  .guide-content {
    h2 {
      font-size: 24px;
    }

    .guide-description {
      font-size: 15px;
    }
  }

  .guide-features {
    grid-template-columns: 1fr;
    gap: 12px;

    .feature-item {
      flex-direction: row;
      justify-content: flex-start;
      text-align: left;

      .el-icon {
        font-size: 20px;
      }
    }
  }

  .guide-suggestions {
    .suggestion-item {
      font-size: 13px;
      padding: 10px 14px;
    }
  }
}
</style>