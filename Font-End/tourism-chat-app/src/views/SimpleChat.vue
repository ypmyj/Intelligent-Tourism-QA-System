<template>
  <div class="simple-chat">
    <h1>智能旅游问答系统</h1>
    <p>这是一个简化版的聊天界面</p>

    <div class="chat-box">
      <div class="messages">
        <div v-for="message in messages" :key="message.id" class="message">
          {{ message.content }}
        </div>
      </div>

      <div class="input-area">
        <el-input
          v-model="inputText"
          placeholder="请输入您的问题..."
          @keyup.enter="sendMessage"
        >
          <template #append>
            <el-button @click="sendMessage" type="primary">发送</el-button>
          </template>
        </el-input>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const inputText = ref('')
const messages = ref([
  { id: 1, content: '您好！我是智能旅游助手，请问有什么可以帮助您的吗？' }
])

const sendMessage = () => {
  if (inputText.value.trim()) {
    messages.value.push({
      id: Date.now(),
      content: `用户: ${inputText.value}`
    })

    // 模拟AI回复
    setTimeout(() => {
      messages.value.push({
        id: Date.now() + 1,
        content: '这是一个测试回复'
      })
    }, 1000)

    inputText.value = ''
  }
}
</script>

<style scoped>
.simple-chat {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

.chat-box {
  border: 1px solid #ddd;
  border-radius: 8px;
  height: 500px;
  display: flex;
  flex-direction: column;
}

.messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  border-bottom: 1px solid #eee;
}

.message {
  margin-bottom: 10px;
  padding: 8px 12px;
  border-radius: 6px;
  background: #f5f5f5;
}

.input-area {
  padding: 20px;
}
</style>