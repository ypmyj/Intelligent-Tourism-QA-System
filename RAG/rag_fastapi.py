"""
rag_fastapi.py - RAG 系统 FastAPI 接口（重构版）
使用模块化设计：VectorStoreManager + DocumentProcessor + ModelFactory
"""
import logging
import uuid
import json
import asyncio
import time
from typing import Dict, List, Optional
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core import documents
from pydantic import BaseModel
from langchain.chains import ConversationalRetrievalChain
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.schema import Document
from langchain.schema.retriever import BaseRetriever
from langchain.callbacks.manager import CallbackManagerForRetrieverRun
from utils import Config
from model_factory import create_embeddings, create_llm
from vector_store_manager import VectorStoreManager
from database_manager import DatabaseManager
from datetime import datetime
# ================================
# 全局配置和日志
# ================================
CONFIG = Config()

# 配置日志
logging.basicConfig(
    level=getattr(logging, CONFIG.logging.level),
    format=CONFIG.logging.format
)

logger = logging.getLogger(__name__)

# ================================
# 全局变量
# ================================
qa_chain = None
vectorstore = None
vectorstore_manager = None
db_manager = None
session_memoeies: Dict[str, ConversationBufferMemory] = {}
# 存储会话总结信息
session_summaries: Dict[str, Dict[str, str]] = {}
# 存储完整的消息信息（包括 timestamp 和 source_documents）
session_messages: Dict[str, List[Dict]] = {}
# ================================
# 请求和响应模型
# ================================

class QuestionRequest(BaseModel):
    question: str
    top_k: Optional[int] = None
    session_id: Optional[str] = None

class AnswerResponse(BaseModel):
    question: str
    answer: str
    source_documents: list = []
    session_id: str = ""

class ConfigResponse(BaseModel):
    """配置信息响应"""
    embedding_model: str
    llm_model: str
    top_k: int
    chunk_size: int
    temperature: float
    hybrid_search_enabled: bool    

class ChatMessage(BaseModel):
    """单条聊天消息"""
    role: str
    content: str
    type: Optional[str] = None  # 消息类型: "user" 或 "assistant"
    timestamp: Optional[int] = None  # 时间戳
    source_documents: Optional[List[Dict]] = []  # 来源文档

class ChatHistoryResponse(BaseModel):
    """聊天历史响应"""
    session_id: str
    messages: List[ChatMessage]

class SessionSummaryRequest(BaseModel):
    """会话总结请求"""
    session_id: str

class SessionSummaryResponse(BaseModel):
    """会话总结响应"""
    session_id: str
    summary: str
    title: str

class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    title: str
    summary: str
    message_count: int
    created_time: str
    last_activity: str    

# ================================
# 核心功能函数
# ================================

class CustomRetriever(BaseRetriever):
    """自定义检索器 - 使用混合检索 + Rerank"""
    
    vectorstore_manager: VectorStoreManager
    top_k: int = 5
    
    class Config:
        arbitrary_types_allowed = True
    
    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun = None
    ) -> List[Document]:
        """
        同步检索方法
        
        Args:
            query: 查询文本
            run_manager: 回调管理器
            
        Returns:
            List[Document]: 检索到的文档列表
        """
        return self.vectorstore_manager.hybrid_search_with_rerank(
            query=query,
            top_k=self.top_k
        )


def initialize_rag_system():
    """
    初始化 RAG 系统（仅加载现有向量数据库，不创建新的）
    """
    global qa_chain, vectorstore_manager, db_manager

    logger.info("=" * 80)
    logger.info("🚀 开始初始化 RAG 系统（仅加载模式）...")
    logger.info("=" * 80)

    try:
        # 0️⃣ 初始化数据库管理器
        logger.info("\n🗄️ Step 0: 初始化数据库管理器...")
        db_manager = DatabaseManager(CONFIG)

        # 1️⃣ 创建向量库管理器
        logger.info("\n🔧 Step 1: 初始化向量库管理器...")
        embedding = create_embeddings(CONFIG)
        vectorstore_manager = VectorStoreManager(CONFIG, embedding=embedding)

        # 2️⃣ 仅加载现有向量库（不创建新的）
        logger.info("\n💾 Step 2: 加载现有向量数据库...")
        try:
            vectorstore_manager.create_or_load_vectorstore()
            logger.info("✅ 向量数据库加载完成")
        except Exception as e:
            logger.error(f"❌ 加载向量数据库失败: {str(e)}")
            logger.error("请确保向量数据库文件存在或先创建向量数据库")
            raise

        # 3️⃣ 创建自定义检索器（支持混合检索 + Rerank）
        logger.info("\n🔍 Step 3: 创建检索器...")
        custom_retriever = CustomRetriever(
            vectorstore_manager=vectorstore_manager,
            top_k=CONFIG.retrieval.top_k
        )
        logger.info("✅ 检索器配置完成（混合检索 + Rerank）")

        # 4️⃣ 创建提示词模板
        logger.info("\n📝 Step 4: 创建提示词模板...")
        qa_prompt = PromptTemplate(
            template=CONFIG.prompts.qa_template,
            input_variables=["context", "question"]
        )

        # 5️⃣ 创建 LLM
        logger.info("\n🤖 Step 5: 初始化 LLM...")
        llm = create_llm(CONFIG)

        # 6️⃣ 创建 RAG 链（兼容会话记忆）
        logger.info("\n⛓️  Step 6: 创建 RAG 链...")

        qa_chain = ConversationalRetrievalChain.from_llm(
            llm=llm,
            retriever=custom_retriever,
            verbose=False,  # 修复中文编码问题
            return_source_documents=True,
            combine_docs_chain_kwargs={"prompt": qa_prompt}
        )

        logger.info("\n" + "=" * 80)
        logger.info("✅ RAG 系统初始化完成！（仅加载现有向量库）")
        logger.info("=" * 80)
        logger.info(f"📊 配置摘要：")
        logger.info(f"  - Embedding: {CONFIG.get_embedding_provider()}")
        logger.info(f"  - LLM: {CONFIG.get_llm_provider()}")
        logger.info(f"  - 混合检索: {'✅ 启用' if CONFIG.retrieval.hybrid_search.enabled else '❌ 禁用'}")
        logger.info(f"  - Rerank: {'✅ 启用' if CONFIG.reranker.enabled else '❌ 禁用'}")
        logger.info(f"  - 召回文档数: {CONFIG.retrieval.top_k}")
        logger.info("=" * 80 + "\n")

    except Exception as e:
        logger.error(f"❌ RAG 系统初始化失败: {str(e)}", exc_info=True)
        raise        


def get_or_create_memory(session_id: str) -> ConversationBufferMemory:
    """
    获取或创建会话记忆
    
    Args:
        session_id: 会话ID
        
    Returns:
        ConversationBufferMemory: 会话记忆对象
    """
    if session_id not in session_memoeies:
        logger.info(f"创建新会话记忆: {session_id}")
        session_memoeies[session_id] = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )    
    return session_memoeies[session_id]



@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动和关闭的生命周期管理"""
    #启动时执行
    logger.info("应用启动中")
    initialize_rag_system()
    logger.info("应用启动完成")

    yield  # 应用运行中

        # 关闭时执行
    logger.info("应用关闭中...")
    if db_manager:
        db_manager.close_pool()
    # 这里可以添加清理逻辑，比如关闭数据库连接等
    logger.info("应用已关闭")

# ================================
# FastAPI 应用（使用 lifespan）
# ================================

# 创建 FastAPI 应用
app = FastAPI(
    title="智能旅游问答助手 RAG API",
    description="基于 RAG 的智能旅游问答系统",
    lifespan=lifespan
)

# 添加CORS中间件
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境中应该限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================================
# API 端点
# ================================

@app.get("/")
async def root():
    """根端点"""
    return {
        "message": "欢迎使用智能旅游问答助手 RAG API",
        "status": "running",
        "features": [
            "混合检索(Vector + BM25)",
            "Rerank 重排序",
            "会话记忆",
            "结构化景点数据"
        ],
        "docs": "/docs"
    }

@app.post("/qa", response_model=AnswerResponse)
async def question_answer(request: QuestionRequest):
    """
    回答用户问题

    Args:
        request: 包含问题的请求体

    Returns:
        AnswerResponse: 包含答案和来源文档的响应
    """
    try:
        # 调试信息：打印请求体
        logger.info(f"收到请求: {request}")
        logger.info(f"问题: {request.question}")
        logger.info(f"会话ID: {request.session_id}")

        if qa_chain is None:
            raise HTTPException(status_code=503, detail="RAG 系统尚未初始化")

        # 如果没有提供 session_id，生成一个新的
        session_id = request.session_id or str(uuid.uuid4())

        # 确保会话存在于数据库中
        if db_manager:
            db_manager.create_session(session_id)

        # 获取或创建该会话的记忆
        memory = get_or_create_memory(session_id)

        # 调用链，传入问题和记忆
        result = qa_chain.invoke({
            "question": request.question,
            "chat_history": memory.chat_memory.messages
        })

        # 准备来源文档
        source_docs = []
        if "source_documents" in result:
            for doc in result["source_documents"]:
                source_docs.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata
                })

        # 手动保存到记忆中（问题和答案）
        memory.save_context(
            {"question": request.question},
            {"answer": result.get("answer", "抱歉，无法生成答案")}
        )

        # 保存消息到数据库
        if db_manager:
            try:
                # 保存用户消息
                db_manager.add_message(session_id, "user", request.question)
                # 保存助手回复
                db_manager.add_message(session_id, "assistant", result.get("answer", "抱歉，无法生成答案"))

                # 记录查询日志
                db_manager.log_query(
                    session_id=session_id,
                    question=request.question,
                    answer=result.get("answer", "抱歉，无法生成答案"),
                    source_documents=source_docs
                )
                logger.info(f"💾 消息已保存到数据库: {session_id}")
            except Exception as db_error:
                logger.error(f"保存消息到数据库失败: {str(db_error)}")

        # 保存完整的消息信息
        current_timestamp = int(time.time() * 1000)  # 毫秒时间戳
        
        if session_id not in session_messages:
            session_messages[session_id] = []
        
        # 保存用户消息
        session_messages[session_id].append({
            "role": "user",
            "type": "user",
            "content": request.question,
            "timestamp": current_timestamp,
            "source_documents": []
        })
        
        # 保存助手消息
        session_messages[session_id].append({
            "role": "assistant",
            "type": "assistant",
            "content": result.get("answer", "抱歉，无法生成答案"),
            "timestamp": current_timestamp + 1,
            "source_documents": source_docs
        })

        # 在响应中添加 session_id（方便前端继续使用）
        logger.info(f"会话 {session_id} 处理完成")          
        
        return AnswerResponse(
            question=request.question,
            answer=result.get("answer", "抱歉，无法生成答案"),
            source_documents=source_docs,
            session_id=session_id
        )

    except Exception as e:
        logger.error(f"问答处理错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"处理问题时出错: {str(e)}")

async def stream_answer_generator(question: str, session_id: str):
    """
    流式生成答案的生成器函数

    Args:
        question: 用户问题
        session_id: 会话ID

    Yields:
        str: JSON格式的流式数据块
    """
    try:
        # 确保会话存在于数据库中
        if db_manager:
            db_manager.create_session(session_id)

        # 发送开始标记
        yield f"data: {json.dumps({'type': 'start', 'session_id': session_id}, ensure_ascii=False)}\n\n"

        if qa_chain is None:
            yield f"data: {json.dumps({'type': 'error', 'message': 'RAG 系统尚未初始化'}, ensure_ascii=False)}\n\n"
            return

        # 获取或创建会话记忆
        memory = get_or_create_memory(session_id)

        # 准备检索文档（在流式输出前完成检索）
        logger.info(f"开始检索相关文档...")
        retriever = CustomRetriever(vectorstore_manager=vectorstore_manager, top_k=CONFIG.retrieval.top_k)
        relevant_docs = retriever._get_relevant_documents(question)

        # 发送检索到的文档信息
        source_docs = []
        for doc in relevant_docs:
            source_docs.append({
                "content": doc.page_content,
                "metadata": doc.metadata
            })

        yield f"data: {json.dumps({'type': 'sources', 'sources': source_docs}, ensure_ascii=False)}\n\n"

        # 创建流式LLM
        logger.info(f"开始生成流式答案...")
        llm = create_llm(CONFIG)

        # 构建上下文
        context = "\n\n".join([doc.page_content for doc in relevant_docs])

        # 构建提示词
        prompt = CONFIG.prompts.qa_template.format(context=context, question=question)

        # 如果有历史对话，添加到prompt中
        if memory.chat_memory.messages:
            history_text = "\n\n".join([
                f"{'用户' if msg.type == 'human' else '助手'}: {msg.content}"
                for msg in memory.chat_memory.messages[-4:]  # 只取最近4条消息
            ])
            prompt = f"历史对话:\n{history_text}\n\n{prompt}"

        # 流式生成答案
        from langchain.schema import HumanMessage
        messages = [HumanMessage(content=prompt)]

        full_answer = ""
        async for chunk in llm.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                content = chunk.content
                full_answer += content

                # 发送内容块
                yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"

                # 添加小延迟以模拟真实的打字效果
                await asyncio.sleep(0.01)

        # 保存到会话记忆
        memory.save_context(
            {"question": question},
            {"answer": full_answer}
        )

        # 保存消息到数据库
        if db_manager:
            try:
                # 保存用户消息
                db_manager.add_message(session_id, "user", question)
                # 保存助手回复
                db_manager.add_message(session_id, "assistant", full_answer)

                # 记录查询日志
                db_manager.log_query(
                    session_id=session_id,
                    question=question,
                    answer=full_answer,
                    source_documents=source_docs
                )
                logger.info(f"💾 流式消息已保存到数据库: {session_id}")
            except Exception as db_error:
                logger.error(f"保存流式消息到数据库失败: {str(db_error)}")

        # 保存完整的消息信息
        current_timestamp = int(time.time() * 1000)  # 毫秒时间戳

        if session_id not in session_messages:
            session_messages[session_id] = []

        # 保存用户消息
        session_messages[session_id].append({
            "role": "user",
            "type": "user",
            "content": question,
            "timestamp": current_timestamp,
            "source_documents": []
        })

        # 保存助手消息
        session_messages[session_id].append({
            "role": "assistant",
            "type": "assistant",
            "content": full_answer,
            "timestamp": current_timestamp + 1,
            "source_documents": source_docs
        })

        # 发送完成标记
        yield f"data: {json.dumps({'type': 'end', 'session_id': session_id, 'full_answer': full_answer}, ensure_ascii=False)}\n\n"

        logger.info(f"流式回答完成，会话 {session_id}")

    except Exception as e:
        logger.error(f"流式问答处理错误: {str(e)}")
        yield f"data: {json.dumps({'type': 'error', 'message': f'处理问题时出错: {str(e)}'}, ensure_ascii=False)}\n\n"

@app.post("/qa/stream")
async def stream_question_answer(request: QuestionRequest):
    """
    流式回答用户问题

    Args:
        request: 包含问题的请求体

    Returns:
        StreamingResponse: 流式响应
    """
    try:
        logger.info(f"收到流式请求: {request}")
        logger.info(f"问题: {request.question}")
        logger.info(f"会话ID: {request.session_id}")

        # 如果没有提供 session_id，生成一个新的
        session_id = request.session_id or str(uuid.uuid4())

        return StreamingResponse(
            stream_answer_generator(request.question, session_id),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
            }
        )

    except Exception as e:
        logger.error(f"流式问答初始化错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"流式问答初始化失败: {str(e)}")

@app.get("/sessions/with-summaries")
async def list_sessions_with_summaries():
    """
    列出所有会话及其总结信息

    Returns:
        dict: 包含总结信息的会话列表
    """
    sessions_info = []

    for session_id in session_memoeies.keys():
        if session_id in session_summaries:
            summary_info = session_summaries[session_id]
        else:
            # 如果没有总结，生成一个简单的
            summary_info = {
                "title": f"会话 {session_id[-6:]}",
                "summary": "暂无总结"
            }

        # 获取消息数量
        memory = session_memoeies[session_id]
        message_count = len(memory.chat_memory.messages)

        sessions_info.append(SessionInfo(
            session_id=session_id,
            title=summary_info["title"],
            summary=summary_info["summary"],
            message_count=message_count,
            created_time=session_id.split('_')[1] if '_' in session_id else "",
            last_activity=""
        ))

    return {
        "sessions": sessions_info,
        "count": len(sessions_info)
    }

@app.get("/sessions/{session_id}", response_model=ChatHistoryResponse)
async def get_session_history(session_id: str):
    """
    获取指定会话的聊天历史
    
    Args:
        session_id: 会话ID
        
    Returns:
        ChatHistoryResponse: 聊天历史
    """
    if session_id not in session_memoeies:
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")

    messages = []
    
    # 优先使用完整消息信息（包含 timestamp 和 source_documents）
    if session_id in session_messages:
        for msg in session_messages[session_id]:
            messages.append(ChatMessage(
                role=msg.get("role", "user"),
                content=msg.get("content", ""),
                type=msg.get("type", msg.get("role", "user")),
                timestamp=msg.get("timestamp"),
                source_documents=msg.get("source_documents", [])
            ))
    else:
        # 降级方案：从 ConversationBufferMemory 获取基本消息
        memory = session_memoeies[session_id]
        current_timestamp = int(time.time() * 1000)
        
        for idx, msg in enumerate(memory.chat_memory.messages):
            messages.append(ChatMessage(
                role="user" if msg.type == "human" else "assistant",
                content=msg.content,
                type="user" if msg.type == "human" else "assistant",
                timestamp=current_timestamp + idx * 1000,  # 模拟时间戳
                source_documents=[]
            ))

    return ChatHistoryResponse(
        session_id=session_id,
        messages=messages
    )    

@app.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """
    清除指定会话的历史记录
    
    Args:
        session_id: 会话ID
        
    Returns:
        dict: 清除结果
    """
    if session_id in session_memoeies:
        del session_memoeies[session_id]
        # 同时删除完整消息信息
        if session_id in session_messages:
            del session_messages[session_id]
        # 删除会话总结
        if session_id in session_summaries:
            del session_summaries[session_id]
        logger.info(f"已清除会话 {session_id}")
        return {"message": f"会话 {session_id} 已清除"} 
    else:
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")

@app.post("/sessions")
async def create_new_session():
    """
    创建新会话

    Returns:
        dict: 新创建的会话信息
    """
    # 生成新的会话ID
    session_id = str(uuid.uuid4())

    # 创建会话记忆
    memory = get_or_create_memory(session_id)

    logger.info(f"创建新会话: {session_id}")

    return {
        "session_id": session_id,
        "message": "新会话创建成功"
    }

@app.get("/sessions")
async def list_session():
    """
    列出所有活跃会话

    Returns:
        dict: 会话列表
    """
    return {
        "sessions": list(session_memoeies.keys()),
        "count": len(session_memoeies)
    }

@app.post("/sessions/{session_id}/summary")
async def generate_session_summary(session_id: str):
    """
    生成会话总结

    Args:
        session_id: 会话ID

    Returns:
        SessionSummaryResponse: 会话总结信息
    """
    if session_id not in session_memoeies:
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")

    try:
        # 获取会话记忆
        memory = session_memoeies[session_id]
        chat_history = memory.chat_memory.messages

        if not chat_history:
            return SessionSummaryResponse(
                session_id=session_id,
                summary="暂无对话内容",
                title="新对话"
            )

        # 构建对话文本
        conversation_text = ""
        for msg in chat_history:
            role = "用户" if msg.type == "human" else "助手"
            conversation_text += f"{role}: {msg.content}\n"

        # 使用LLM生成总结
        summary_prompt = f"""
请为以下旅游咨询对话生成一个简洁的总结和标题：

对话内容：
{conversation_text}

请按以下格式返回：
标题：5-10个字，概括对话主题
总结：50-100字，总结对话的主要内容和结果

注意：
1. 标题要简洁明了，反映对话的核心主题
2. 总结要突出用户关心的问题和获得的解答
3. 使用简洁的中文表达
"""

        # 调用LLM生成总结
        if qa_chain is None:
            raise HTTPException(status_code=503, detail="RAG 系统尚未初始化")

        # 使用LLM直接生成总结
        from langchain.schema import HumanMessage
        messages_for_summary = [HumanMessage(content=summary_prompt)]

        # 获取LLM实例
        llm = create_llm(CONFIG)
        result = await llm.ainvoke(messages_for_summary)

        # 解析LLM返回的结果
        if hasattr(result, 'content'):
            response_text = result.content
        else:
            response_text = str(result)

        # 提取标题和总结
        title = "旅游咨询对话"
        summary = "用户进行了旅游相关咨询"

        for line in response_text.split('\n'):
            if line.startswith('标题：'):
                title = line.replace('标题：', '').strip()
            elif line.startswith('总结：'):
                summary = line.replace('总结：', '').strip()

        # 存储总结信息
        session_summaries[session_id] = {
            "title": title,
            "summary": summary
        }

        logger.info(f"为会话 {session_id} 生成总结: {title}")

        return SessionSummaryResponse(
            session_id=session_id,
            summary=summary,
            title=title
        )

    except Exception as e:
        logger.error(f"生成会话总结失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"生成会话总结失败: {str(e)}")

@app.get("/sessions/{session_id}/summary")
async def get_session_summary(session_id: str):
    """
    获取会话总结

    Args:
        session_id: 会话ID

    Returns:
        SessionSummaryResponse: 会话总结信息
    """
    if session_id not in session_memoeies:
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")

    # 如果已有总结，直接返回
    if session_id in session_summaries:
        summary_info = session_summaries[session_id]
        return SessionSummaryResponse(
            session_id=session_id,
            summary=summary_info["summary"],
            title=summary_info["title"]
        )

    # 如果没有总结，自动生成一个
    return await generate_session_summary(session_id)

    

@app.get("/config", response_model=ConfigResponse)
async def get_config():
    """
    获取当前配置信息
    
    Returns:
        ConfigResponse: 当前系统配置
    """
    return ConfigResponse(
        embedding_model=CONFIG.get_embedding_provider(),
        llm_model=CONFIG.get_llm_provider(),
        top_k=CONFIG.retrieval.top_k,
        chunk_size=CONFIG.text_splitter.chunk_size,
        temperature=CONFIG.model.llm.temperature,
        hybrid_search_enabled=CONFIG.retrieval.hybrid_search.enabled,
        reranker_enabled=CONFIG.reranker.enabled
    )

@app.post("/reload")
async def reload_config():
    """
    重新加载配置并重新初始化 RAG 系统
    
    Returns:
        dict: 重载结果
    """
    try:
        logger.info("重新加载配置...")
        CONFIG.reload()
        initialize_rag_system()
        return {
            "message": "配置已重新加载，RAG 系统已重新初始化",
            "config": {
                "embedding": CONFIG.get_embedding_provider(),
                "llm": CONFIG.get_llm_provider(),
                "hybrid_search": CONFIG.retrieval.hybrid_search.enabled,
                "reranker": CONFIG.reranker.enabled
            }            
            }
    except Exception as e:
        logger.error(f"重新加载配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"重新加载失败: {str(e)}")

@app.get("/pool_status")
async def get_pool_status():
    """
    获取数据库连接池状态
    
    Returns:
        dict: 连接池状态信息
    """
    if db_manager:
        return {
            "database": db_manager.get_pool_status(),
            "timestamp": datetime.now().isoformat()
        }
    else:
        return {
            "status": "disabled",
            "message": "数据库功能未启用"
        }


@app.get("/statistics")
async def get_statistics(session_id: Optional[str] = None, days: int = 7):
    """
    获取查询统计信息
    
    Args:
        session_id: 会话ID（可选）
        days: 统计最近几天（默认7天）
        
    Returns:
        dict: 统计信息
    """
    if db_manager:
        stats = db_manager.get_query_statistics(session_id, days)
        return {
            "statistics": stats,
            "period_days": days,
            "session_id": session_id
        }
    else:
        raise HTTPException(status_code=503, detail="数据库功能未启用")

@app.get("/health")
async def health_check():
    """
    健康检查端点
    
    Returns:
        dict: 系统健康状态
    """
    return {
        "status": "healthy",
        "rag_initialized": qa_chain is not None,
        "vectorstore_ready": vectorstore_manager is not None and vectorstore_manager.vectorstore is not None,
        "hybrid_search_enabled": CONFIG.retrieval.hybrid_search.enabled if qa_chain else False,
        "reranker_enabled": CONFIG.reranker.enabled if qa_chain else False
    }


# ================================
# 运行应用
# ================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=CONFIG.api.host,
        port=CONFIG.api.port,
        log_level="info"
    )