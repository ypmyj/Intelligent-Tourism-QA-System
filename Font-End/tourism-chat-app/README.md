# 智能旅游问答系统 - 前端应用

这是一个基于Vue 3 + TypeScript的现代化前端应用，为智能旅游问答系统提供用户界面。

## 功能特性

### 核心功能
- 🤖 **智能问答**: 基于RAG技术的智能旅游问答
- 💬 **多会话管理**: 支持多个对话会话，会话历史持久化
- 📱 **响应式设计**: 完美适配桌面端和移动端
- 🎯 **景点信息卡片**: 结构化展示旅游景点详细信息

### 用户体验
- ✨ **欢迎指南**: 新用户友好的使用指导
- 🔄 **实时状态**: 消息发送状态实时反馈
- 🎨 **现代化UI**: 基于Element Plus的美观界面
- ⚡ **快速响应**: 优化的用户体验

## 技术栈

- **框架**: Vue 3 + Composition API
- **语言**: TypeScript
- **UI库**: Element Plus
- **状态管理**: Pinia
- **路由**: Vue Router
- **构建工具**: Vite
- **HTTP客户端**: Axios
- **样式**: SCSS

## 快速开始

### 环境要求
- Node.js >= 16.0.0
- npm >= 8.0.0

### 安装依赖
```bash
npm install
```

### 启动开发服务器
```bash
npm run dev
```

应用将在 `http://localhost:5173` 启动

### 构建生产版本
```bash
npm run build
```

## 配置说明

### API地址配置
在 `src/utils/request.ts` 中配置后端API地址：

```typescript
const request: AxiosInstance = axios.create({
  baseURL: 'http://localhost:8000', // 修改为您的FastAPI服务地址
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})
```

## 主要组件

- **MessageItem**: 消息展示组件，支持用户消息和AI回复的不同样式
- **InputBox**: 智能输入框，支持快捷键操作
- **AttractionCard**: 景点信息卡片，结构化展示旅游信息
- **MobileSidebar**: 移动端侧边栏，提供响应式会话管理
- **WelcomeGuide**: 欢迎指南，为用户提供使用建议

## 项目结构

```
src/
├── api/              # API接口封装
├── components/       # 组件
│   └── Chat/         # 聊天相关组件
├── stores/           # 状态管理
├── types/            # TypeScript类型定义
├── utils/            # 工具函数
└── views/            # 页面组件
```

## 注意事项

1. **后端依赖**: 请确保FastAPI后端服务正常运行
2. **CORS配置**: 后端需要配置允许前端域名的跨域请求
3. **API地址**: 根据实际部署情况修改API基础地址

## 开发说明

### 推荐IDE设置
- [VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar)

### 浏览器开发工具
- Chrome: [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
- Firefox: [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)

---

**注意**: 请确保后端FastAPI服务在 `http://localhost:8000` 运行，否则前端应用将无法正常工作。
