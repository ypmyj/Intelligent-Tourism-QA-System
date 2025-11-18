import { createRouter, createWebHistory } from 'vue-router'
import ModernChat from '../views/ModernChat.vue'
import SimpleChatWorking from '../views/SimpleChatWorking.vue'
import TestPage from '../views/TestPage.vue'
import TestApi from '../views/TestApi.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: ModernChat,
    },
    {
      path: '/chat',
      name: 'chat',
      component: ModernChat,
    },
    {
      path: '/chat-old',
      name: 'chat-old',
      component: SimpleChatWorking,
    },
    {
      path: '/test',
      name: 'test',
      component: TestPage,
    },
    {
      path: '/api-test',
      name: 'api-test',
      component: TestApi,
    },
  ],
})

export default router
