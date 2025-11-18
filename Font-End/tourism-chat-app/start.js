import { createServer } from 'vite'

async function startServer() {
  const server = await createServer({
    server: {
      port: 5173,
      host: true
    }
  })

  await server.listen()

  console.log('🚀 开发服务器已启动!')
  console.log('📍 地址: http://localhost:5173')
  console.log('📍 局域网地址: http://localhost:5173')
}

startServer().catch(console.error)