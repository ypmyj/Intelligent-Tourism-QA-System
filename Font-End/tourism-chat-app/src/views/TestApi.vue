<template>
  <div class="test-api">
    <div class="page-header">
      <h1>🧪 API 测试控制台</h1>
      <div class="connection-status">
        <span :class="['status-indicator', connectionStatus]"></span>
        <span>{{ connectionStatusText }}</span>
      </div>
    </div>

    <div class="test-grid">
      <!-- 基础连接测试 -->
      <div class="test-card">
        <h3>🔗 基础连接测试</h3>
        <div class="test-buttons">
          <button @click="testHealth" :disabled="loading" class="btn-primary">
            <span v-if="!loading">🏥 Health Check</span>
            <span v-else class="loading-spinner"></span>
          </button>
          <button @click="testConfig" :disabled="loading" class="btn-secondary">
            ⚙️ 系统配置
          </button>
        </div>
        <div v-if="healthResult" class="result success">
          <h4>✅ Health 响应</h4>
          <div class="result-content">
            <div class="status-badges">
              <span :class="['badge', healthResult.status === 'healthy' ? 'success' : 'error']">
                {{ healthResult.status === 'healthy' ? '系统正常' : '系统异常' }}
              </span>
              <span :class="['badge', healthResult.rag_initialized ? 'success' : 'warning']">
                RAG: {{ healthResult.rag_initialized ? '已初始化' : '未初始化' }}
              </span>
              <span :class="['badge', healthResult.vectorstore_ready ? 'success' : 'error']">
                向量库: {{ healthResult.vectorstore_ready ? '就绪' : '未就绪' }}
              </span>
              <span :class="['badge', healthResult.hybrid_search_enabled ? 'success' : 'warning']">
                混合检索: {{ healthResult.hybrid_search_enabled ? '已启用' : '未启用' }}
              </span>
              <span :class="['badge', healthResult.reranker_enabled ? 'success' : 'warning']">
                重排序: {{ healthResult.reranker_enabled ? '已启用' : '未启用' }}
              </span>
            </div>
          </div>
        </div>
        <div v-if="configResult" class="result info">
          <h4>⚙️ 系统配置</h4>
          <pre class="config-display">{{ formatConfig(configResult) }}</pre>
        </div>
      </div>

      <!-- QA功能测试 -->
      <div class="test-card">
        <h3>💬 问答功能测试</h3>
        <div class="qa-section">
          <div class="preset-questions">
            <h4>快速测试问题:</h4>
            <div class="preset-buttons">
              <button
                v-for="preset in presetQuestions"
                :key="preset.id"
                @click="testQuestion = preset.question"
                class="btn-preset"
                :disabled="loading"
              >
                {{ preset.label }}
              </button>
            </div>
          </div>

          <div class="input-group">
            <textarea
              v-model="testQuestion"
              placeholder="输入测试问题..."
              @keydown.enter.ctrl.exact.prevent="testQA"
              :disabled="loading"
              rows="3"
            ></textarea>
            <div class="input-actions">
              <button @click="testQA" :disabled="loading || !testQuestion.trim()" class="btn-primary">
                <span v-if="!loading">🚀 发送测试</span>
                <span v-else class="loading-spinner"></span>
              </button>
              <button @click="clearQA" :disabled="loading" class="btn-secondary">
                🗑️ 清空
              </button>
            </div>
          </div>
          <div class="input-hint">💡 提示：Ctrl+Enter 快速发送</div>
        </div>

        <div v-if="qaResult" class="result qa-result">
          <div class="qa-header">
            <h4>💭 AI 回答</h4>
            <div class="qa-meta">
              <span class="session-id">会话: {{ qaResult.session_id }}</span>
              <span v-if="qaResponseTime" class="response-time">⏱️ {{ qaResponseTime }}ms</span>
            </div>
          </div>
          <div class="qa-content">
            <div class="answer-text" v-html="formatAnswer(qaResult.answer)"></div>
            <div v-if="qaResult.source_documents && qaResult.source_documents.length > 0" class="source-info">
              <details>
                <summary>📚 参考来源 ({{ qaResult.source_documents.length }})</summary>
                <ul>
                  <li v-for="(doc, index) in qaResult.source_documents.slice(0, 5)" :key="index">
                    <strong>来源 {{ index + 1 }}:</strong> {{ doc.content?.substring(0, 150) }}...
                    <div v-if="doc.metadata" class="doc-metadata">
                      <small>{{ JSON.stringify(doc.metadata, null, 2) }}</small>
                    </div>
                  </li>
                </ul>
              </details>
            </div>
          </div>
        </div>
      </div>

      <!-- 会话管理测试 -->
      <div class="test-card">
        <h3>📁 会话管理测试</h3>
        <div class="session-controls">
          <button @click="createNewSession" :disabled="loading" class="btn-primary">
            ➕ 创建新会话
          </button>
          <input
            v-model="sessionIdToTest"
            placeholder="输入会话ID..."
            class="session-input"
          />
          <button @click="getSession" :disabled="loading || !sessionIdToTest.trim()" class="btn-secondary">
            🔍 获取会话
          </button>
          <button @click="clearSession" :disabled="loading || !sessionIdToTest.trim()" class="btn-danger">
            🗑️ 清空会话
          </button>
        </div>
        <div v-if="sessionResult" class="result info">
          <h4>📂 会话信息</h4>
          <pre>{{ JSON.stringify(sessionResult, null, 2) }}</pre>
        </div>
      </div>

      <!-- 统计信息测试 -->
      <div class="test-card">
        <h3>📊 统计信息测试</h3>
        <button @click="testStats" :disabled="loading" class="btn-primary">
          📈 获取统计信息
        </button>
        <div v-if="statsResult" class="result info">
          <h4>📊 使用统计</h4>
          <div class="stats-grid">
            <div class="stat-item">
              <span class="stat-label">总查询数:</span>
              <span class="stat-value">{{ statsResult.total_queries || 'N/A' }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">平均响应时间:</span>
              <span class="stat-value">{{ statsResult.average_response_time ? statsResult.average_response_time + 'ms' : 'N/A' }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">会话数量:</span>
              <span class="stat-value">{{ statsResult.session_count || 'N/A' }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">今日查询:</span>
              <span class="stat-value">{{ statsResult.today_queries || 'N/A' }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 错误显示 -->
    <div v-if="error" class="error-panel">
      <h3>❌ 错误信息</h3>
      <pre>{{ error }}</pre>
    </div>

    <!-- 系统状态面板 -->
    <div class="system-status">
      <h3>🖥️ 系统信息</h3>
      <div class="status-grid">
        <div class="status-item">
          <span class="label">前端地址:</span>
          <span class="value">http://localhost:5174</span>
        </div>
        <div class="status-item">
          <span class="label">后端地址:</span>
          <span class="value">http://localhost:8002</span>
        </div>
        <div class="status-item">
          <span class="label">连接状态:</span>
          <span :class="['value', connectionStatus]">{{ connectionStatusText }}</span>
        </div>
        <div class="status-item">
          <span class="label">加载状态:</span>
          <span class="value">{{ loading ? '🔄 处理中...' : '✅ 空闲' }}</span>
        </div>
        <div class="status-item">
          <span class="label">最后测试:</span>
          <span class="value">{{ lastTestTime || '未测试' }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import ApiService from '@/api'

// 响应式数据
const loading = ref(false)
const error = ref('')
const connectionStatus = ref<'connected' | 'disconnected' | 'unknown'>('unknown')
const connectionStatusText = ref('检测中...')
const lastTestTime = ref('')

// 测试结果
const healthResult = ref<any>(null)
const configResult = ref<any>(null)
const qaResult = ref<any>(null)
const qaResponseTime = ref(0)
const sessionResult = ref<any>(null)
const statsResult = ref<any>(null)

// 测试输入
const testQuestion = ref('四川有哪些著名的旅游景点？')
const sessionIdToTest = ref('')

// 预设问题
const presetQuestions = [
  { id: 1, label: '🏔️ 四川景点', question: '四川有哪些著名的旅游景点？' },
  { id: 2, label: '🏛️ 北京故宫', question: '北京故宫有什么历史意义？' },
  { id: 3, label: '🌃 上海外滩', question: '上海外滩有什么特色？' },
  { id: 4, label: '🏮 西安文化', question: '西安有哪些历史文化景点？' },
  { id: 5, label: '🌊 杭州西湖', question: '杭州西湖十景有哪些？' }
]

// 检查连接状态
const checkConnection = async () => {
  try {
    const health = await ApiService.getHealth()
    connectionStatus.value = health.status === 'healthy' ? 'connected' : 'disconnected'
    connectionStatusText.value = health.status === 'healthy' ? '连接正常' : '连接异常'
  } catch (err) {
    connectionStatus.value = 'disconnected'
    connectionStatusText.value = '连接失败'
  }
}

// 测试健康检查
const testHealth = async () => {
  loading.value = true
  error.value = ''
  try {
    const startTime = Date.now()
    const result = await ApiService.getHealth()
    const responseTime = Date.now() - startTime

    healthResult.value = result
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success(`Health检查成功 (${responseTime}ms)`)
    await checkConnection()
  } catch (err: any) {
    error.value = `Health检查失败: ${err.message}`
    ElMessage.error('Health检查失败')
    connectionStatus.value = 'disconnected'
    connectionStatusText.value = '连接失败'
  } finally {
    loading.value = false
  }
}

// 测试配置
const testConfig = async () => {
  loading.value = true
  error.value = ''
  try {
    const startTime = Date.now()
    const result = await ApiService.getConfig()
    const responseTime = Date.now() - startTime

    configResult.value = result
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success(`配置获取成功 (${responseTime}ms)`)
  } catch (err: any) {
    error.value = `配置获取失败: ${err.message}`
    ElMessage.error('配置获取失败')
  } finally {
    loading.value = false
  }
}

// 测试问答
const testQA = async () => {
  if (!testQuestion.value.trim()) return

  loading.value = true
  error.value = ''
  try {
    const startTime = Date.now()
    const result = await ApiService.chat({
      question: testQuestion.value.trim(),
      session_id: 'api_test_session'
    })
    const responseTime = Date.now() - startTime

    qaResult.value = result
    qaResponseTime.value = responseTime
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success(`问答测试成功 (${responseTime}ms)`)
  } catch (err: any) {
    error.value = `问答测试失败: ${err.message}`
    if (err.response?.data) {
      error.value += `\n详细错误: ${JSON.stringify(err.response.data, null, 2)}`
    }
    ElMessage.error('问答测试失败')
  } finally {
    loading.value = false
  }
}

// 清空问答结果
const clearQA = () => {
  qaResult.value = null
  qaResponseTime.value = 0
  testQuestion.value = ''
}

// 创建新会话
const createNewSession = async () => {
  loading.value = true
  error.value = ''
  try {
    const result = await ApiService.createSession()
    sessionIdToTest.value = result.session_id || result.id
    sessionResult.value = result
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success('新会话创建成功')
  } catch (err: any) {
    error.value = `创建会话失败: ${err.message}`
    ElMessage.error('创建会话失败')
  } finally {
    loading.value = false
  }
}

// 获取会话
const getSession = async () => {
  if (!sessionIdToTest.value.trim()) return

  loading.value = true
  error.value = ''
  try {
    const result = await ApiService.getSession(sessionIdToTest.value.trim())
    sessionResult.value = result
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success('会话获取成功')
  } catch (err: any) {
    error.value = `获取会话失败: ${err.message}`
    ElMessage.error('获取会话失败')
  } finally {
    loading.value = false
  }
}

// 清空会话
const clearSession = async () => {
  if (!sessionIdToTest.value.trim()) return

  loading.value = true
  error.value = ''
  try {
    await ApiService.clearSession(sessionIdToTest.value.trim())
    sessionResult.value = { message: '会话已清空' }
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success('会话清空成功')
  } catch (err: any) {
    error.value = `清空会话失败: ${err.message}`
    ElMessage.error('清空会话失败')
  } finally {
    loading.value = false
  }
}

// 测试统计信息
const testStats = async () => {
  loading.value = true
  error.value = ''
  try {
    const result = await ApiService.getStats()
    statsResult.value = result
    lastTestTime.value = new Date().toLocaleTimeString()

    ElMessage.success('统计信息获取成功')
  } catch (err: any) {
    error.value = `获取统计失败: ${err.message}`
    ElMessage.error('获取统计失败')
  } finally {
    loading.value = false
  }
}

// 格式化配置显示
const formatConfig = (config: any) => {
  if (!config) return ''
  return JSON.stringify(config, null, 2)
}

// 格式化回答内容
const formatAnswer = (answer: string) => {
  if (!answer) return ''
  return answer
    .replace(/\n/g, '<br>')
    .replace(/•/g, '&nbsp;&nbsp;•')
    .replace(/(\d+\.\s)/g, '<br><strong>$1</strong>')
    .replace(/(\*\*(.*?)\*\*)/g, '<strong>$2</strong>')
}

// 组件挂载时检查连接
onMounted(() => {
  checkConnection()
})
</script>

<style scoped>
.test-api {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
  background: #f5f7fa;
  min-height: 100vh;
}

/* 页面头部 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  padding: 24px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.page-header h1 {
  margin: 0;
  color: #2c3e50;
  font-size: 32px;
  font-weight: 600;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 500;
}

.status-indicator {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
  animation: pulse 2s infinite;
}

.status-indicator.connected {
  background: #52c41a;
  box-shadow: 0 0 0 3px rgba(82, 196, 26, 0.2);
}

.status-indicator.disconnected {
  background: #ff4d4f;
  box-shadow: 0 0 0 3px rgba(255, 77, 79, 0.2);
}

.status-indicator.unknown {
  background: #faad14;
  box-shadow: 0 0 0 3px rgba(250, 173, 20, 0.2);
}

@keyframes pulse {
  0% {
    box-shadow: 0 0 0 0 currentColor;
  }
  70% {
    box-shadow: 0 0 0 6px rgba(0, 0, 0, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(0, 0, 0, 0);
  }
}

/* 测试网格 */
.test-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

/* 测试卡片 */
.test-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  border: 1px solid #e8e8e8;
}

.test-card h3 {
  margin: 0 0 20px 0;
  color: #2c3e50;
  font-size: 20px;
  font-weight: 600;
  border-bottom: 2px solid #f0f0f0;
  padding-bottom: 10px;
}

/* 按钮样式 */
.test-buttons {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  padding: 10px 20px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: #f8f9fa;
  color: #495057;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  padding: 10px 20px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s ease;
}

.btn-secondary:hover:not(:disabled) {
  background: #e9ecef;
  border-color: #adb5bd;
}

.btn-danger {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  border: none;
  border-radius: 8px;
  padding: 10px 20px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s ease;
}

.btn-danger:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(245, 87, 108, 0.4);
}

.btn-preset {
  background: #e3f2fd;
  color: #1976d2;
  border: 1px solid #bbdefb;
  border-radius: 20px;
  padding: 6px 12px;
  cursor: pointer;
  font-size: 12px;
  font-weight: 500;
  transition: all 0.2s ease;
}

.btn-preset:hover:not(:disabled) {
  background: #bbdefb;
  transform: translateY(-1px);
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed !important;
  transform: none !important;
}

/* 加载动画 */
.loading-spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top: 2px solid white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

/* 结果显示 */
.result {
  margin-top: 20px;
  border-radius: 8px;
  overflow: hidden;
}

.result.success {
  background: #f6ffed;
  border: 1px solid #b7eb8f;
}

.result.info {
  background: #f0f9ff;
  border: 1px solid #bae7ff;
}

.result.qa-result {
  background: #fafafa;
  border: 1px solid #e8e8e8;
}

.result h4 {
  margin: 0;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.02);
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  font-size: 16px;
  font-weight: 600;
}

.result-content {
  padding: 16px;
}

/* 状态徽章 */
.status-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.badge {
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.badge.success {
  background: #f6ffed;
  color: #52c41a;
  border: 1px solid #b7eb8f;
}

.badge.warning {
  background: #fffbe6;
  color: #faad14;
  border: 1px solid #ffe58f;
}

.badge.error {
  background: #fff2f0;
  color: #ff4d4f;
  border: 1px solid #ffccc7;
}

/* QA 测试区域 */
.qa-section h4 {
  margin: 0 0 12px 0;
  color: #666;
  font-size: 14px;
  font-weight: 500;
}

.preset-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.input-group {
  margin-bottom: 16px;
}

.input-group textarea {
  width: 100%;
  padding: 12px;
  border: 2px solid #e8e8e8;
  border-radius: 8px;
  outline: none;
  resize: vertical;
  font-size: 14px;
  line-height: 1.5;
  font-family: inherit;
  transition: border-color 0.2s ease;
}

.input-group textarea:focus {
  border-color: #667eea;
}

.input-actions {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}

.input-hint {
  font-size: 12px;
  color: #999;
  margin-top: 8px;
}

/* QA 结果样式 */
.qa-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.02);
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}

.qa-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #666;
}

.qa-content {
  padding: 16px;
}

.answer-text {
  line-height: 1.6;
  color: #333;
  margin-bottom: 16px;
}

.source-info details {
  background: #f8f9fa;
  border: 1px solid #e9ecef;
  border-radius: 6px;
  padding: 12px;
}

.source-info summary {
  cursor: pointer;
  font-weight: 500;
  color: #495057;
  outline: none;
  user-select: none;
}

.source-info ul {
  margin: 8px 0 0 0;
  padding-left: 20px;
}

.source-info li {
  margin-bottom: 8px;
  line-height: 1.4;
  color: #666;
}

.doc-metadata {
  margin-top: 4px;
  padding: 8px;
  background: white;
  border-radius: 4px;
  border: 1px solid #e9ecef;
}

/* 会话管理 */
.session-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}

.session-input {
  flex: 1;
  min-width: 200px;
  padding: 10px 12px;
  border: 2px solid #e8e8e8;
  border-radius: 8px;
  outline: none;
  font-size: 14px;
  transition: border-color 0.2s ease;
}

.session-input:focus {
  border-color: #667eea;
}

/* 统计信息 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
  padding: 16px;
}

.stat-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
  border-left: 4px solid #667eea;
}

.stat-label {
  font-weight: 500;
  color: #666;
}

.stat-value {
  font-weight: 600;
  color: #333;
}

/* 错误面板 */
.error-panel {
  background: #fff2f0;
  border: 1px solid #ffccc7;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 20px;
}

.error-panel h3 {
  margin: 0 0 12px 0;
  color: #ff4d4f;
  font-size: 18px;
  font-weight: 600;
}

/* 系统状态 */
.system-status {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  border: 1px solid #e8e8e8;
}

.system-status h3 {
  margin: 0 0 20px 0;
  color: #2c3e50;
  font-size: 20px;
  font-weight: 600;
  border-bottom: 2px solid #f0f0f0;
  padding-bottom: 10px;
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 12px;
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
  border-left: 4px solid #667eea;
}

.status-item .label {
  font-weight: 500;
  color: #666;
}

.status-item .value {
  font-family: 'Monaco', 'Menlo', monospace;
  font-size: 13px;
  color: #333;
  background: white;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #e8e8e8;
}

.status-item .value.connected {
  color: #52c41a;
  border-color: #b7eb8f;
  background: #f6ffed;
}

.status-item .value.disconnected {
  color: #ff4d4f;
  border-color: #ffccc7;
  background: #fff2f0;
}

/* 代码显示 */
pre, .config-display {
  background: #f8f9fa;
  border: 1px solid #e9ecef;
  border-radius: 6px;
  padding: 12px;
  font-family: 'Monaco', 'Menlo', 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.4;
  overflow-x: auto;
  white-space: pre-wrap;
  word-wrap: break-word;
  max-height: 400px;
  overflow-y: auto;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .test-api {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    gap: 12px;
    text-align: center;
  }

  .page-header h1 {
    font-size: 24px;
  }

  .test-grid {
    grid-template-columns: 1fr;
  }

  .test-buttons {
    flex-direction: column;
  }

  .session-controls {
    flex-direction: column;
  }

  .session-input {
    min-width: 100%;
  }

  .status-grid {
    grid-template-columns: 1fr;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .qa-header {
    flex-direction: column;
    gap: 8px;
    align-items: flex-start;
  }

  .qa-meta {
    flex-direction: column;
    gap: 4px;
  }
}
</style>