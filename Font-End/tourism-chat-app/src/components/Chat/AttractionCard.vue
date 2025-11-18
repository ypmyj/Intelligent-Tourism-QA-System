<template>
  <div class="attraction-card">
    <el-card class="attraction-info" shadow="hover">
      <!-- 头部信息 -->
      <template #header>
        <div class="card-header">
          <div class="attraction-name">
            <el-icon><Location /></el-icon>
            <span>{{ attraction.name }}</span>
          </div>
          <div class="attraction-rating">
            <el-rate
              v-model="rating"
              disabled
              show-score
              text-color="#ff9900"
              score-template="{value}"
              size="small"
            />
          </div>
        </div>
      </template>

      <!-- 基本信息 -->
      <div class="basic-info">
        <div class="info-item" v-if="attraction.address">
          <el-icon><MapLocation /></el-icon>
          <span>{{ attraction.address }}</span>
        </div>
        <div class="info-item" v-if="attraction.openingHours">
          <el-icon><Clock /></el-icon>
          <span>{{ attraction.openingHours }}</span>
        </div>
        <div class="info-item" v-if="attraction.suggestedVisitTime">
          <el-icon><Timer /></el-icon>
          <span>建议游玩：{{ attraction.suggestedVisitTime }}</span>
        </div>
        <div class="info-item" v-if="attraction.ticketPrice">
          <el-icon><Tickets /></el-icon>
          <span>门票：{{ attraction.ticketPrice }}</span>
        </div>
      </div>

      <!-- 描述信息 -->
      <div class="description" v-if="attraction.description">
        <el-text line-clamp="3">
          {{ attraction.description }}
        </el-text>
      </div>

      <!-- 最佳季节 -->
      <div class="seasons" v-if="attraction.bestSeasons && attraction.bestSeasons.length">
        <div class="seasons-label">最佳游玩季节：</div>
        <div class="seasons-list">
          <el-tag
            v-for="season in attraction.bestSeasons"
            :key="season"
            size="small"
            type="success"
            effect="light"
          >
            {{ season }}
          </el-tag>
        </div>
      </div>

      <!-- 图片展示 -->
      <div class="images" v-if="attraction.images && attraction.images.length">
        <el-image
          v-for="(image, index) in displayImages"
          :key="index"
          :src="image"
          :alt="`${attraction.name}图片${index + 1}`"
          fit="cover"
          class="attraction-image"
          :preview-src-list="attraction.images"
          :initial-index="index"
        />
        <div v-if="hasMoreImages" class="more-images">
          +{{ attraction.images.length - maxDisplayImages }}
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Location, MapLocation, Clock, Timer, Tickets } from '@element-plus/icons-vue'
import type { AttractionInfo } from '@/types'

interface Props {
  attraction: AttractionInfo
}

const props = defineProps<Props>()

// 评分（处理小数评分）
const rating = computed(() => {
  return Number(props.attraction.rating) || 0
})

// 最大显示图片数量
const maxDisplayImages = 3

// 显示的图片列表
const displayImages = computed(() => {
  return props.attraction.images?.slice(0, maxDisplayImages) || []
})

// 是否有更多图片
const hasMoreImages = computed(() => {
  return (props.attraction.images?.length || 0) > maxDisplayImages
})
</script>

<style scoped lang="scss">
.attraction-card {
  margin-top: 12px;
}

.attraction-info {
  border: 1px solid #e4e7ed;

  :deep(.el-card__header) {
    padding: 16px 20px;
    background: #f8f9fa;
    border-bottom: 1px solid #e4e7ed;
  }

  :deep(.el-card__body) {
    padding: 20px;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;

  .attraction-name {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 16px;
    font-weight: 600;
    color: #303133;

    .el-icon {
      color: #409eff;
    }
  }

  .attraction-rating {
    flex-shrink: 0;

    :deep(.el-rate__text) {
      font-size: 12px;
      margin-left: 4px;
    }
  }
}

.basic-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;

  .info-item {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    color: #606266;

    .el-icon {
      color: #909399;
      font-size: 16px;
      flex-shrink: 0;
    }

    span {
      line-height: 1.5;
    }
  }
}

.description {
  margin-bottom: 16px;
  padding: 12px 16px;
  background: #f8f9fa;
  border-radius: 6px;
  border-left: 3px solid #409eff;

  :deep(.el-text) {
    font-size: 14px;
    line-height: 1.6;
    color: #606266;
  }
}

.seasons {
  margin-bottom: 16px;

  .seasons-label {
    font-size: 14px;
    font-weight: 500;
    color: #303133;
    margin-bottom: 8px;
  }

  .seasons-list {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;

    .el-tag {
      font-size: 12px;
    }
  }
}

.images {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 8px;
  position: relative;

  .attraction-image {
    width: 100%;
    height: 100px;
    border-radius: 6px;
    cursor: pointer;
    transition: transform 0.2s;

    &:hover {
      transform: scale(1.02);
    }

    :deep(.el-image__inner) {
      border-radius: 6px;
    }
  }

  .more-images {
    position: absolute;
    bottom: 8px;
    right: 8px;
    background: rgba(0, 0, 0, 0.7);
    color: white;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 500;
  }
}

// 响应式设计
@media (max-width: 768px) {
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;

    .attraction-name {
      font-size: 15px;
    }
  }

  .basic-info {
    .info-item {
      font-size: 13px;

      .el-icon {
        font-size: 14px;
      }
    }
  }

  .images {
    grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));

    .attraction-image {
      height: 80px;
    }
  }
}
</style>