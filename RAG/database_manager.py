"""
database_manager.py - MySQL 数据库管理模块
"""
from email import message
import logging
import json
from datetime import datetime
from typing import List, Optional, Dict
from contextlib import contextmanager
from click import option
from sqlalchemy import (
    ForeignKey, create_engine, delete, text, Table, Column, Integer, String, 
    DateTime, Text, Enum, BigInteger, JSON, MetaData, Index
)
from sqlalchemy.pool import QueuePool
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from utils import Config
from datetime import datetime, timezone
from sqlalchemy import func


logger = logging.getLogger(__name__)

class DatabaseManager:
    """MySQL 数据库管理器（使用 SQLAlchemy 连接池）"""

    def __init__(self, config: Config):
        """
        初始化数据库管理器
        
        Args:
            config: 配置对象
        """
        self.config = config
        self.db_config = config.database
        self.engine = None
        self.SessionLocal = None
        self.connection_pool = []
        self.metadata = MetaData()

        if self.db_config and self.db_config.enabled:
            self._initialize_engine()
            self._define_tables()
            self._test_connection()
            logger.info("✅ MySQL 数据库连接成功")
            logger.info(f"📊 连接池配置: pool_size={self.db_config.pool_size}, "
                       f"max_overflow={self.db_config.max_overflow}")
        else:
            logger.warning("⚠️ 数据库功能未启用")

    def _initialize_engine(self):
        """初始化 SQLAlchemy 引擎和连接池"""
        try:
            # 构建连接字符串
            connection_url = (
                f"mysql+pymysql://{self.db_config.user}:{self.db_config.password}"
                f"@{self.db_config.host}:{self.db_config.port}/{self.db_config.database}"
                f"?charset={self.db_config.charset}"
            )

            # 创建引擎（配置连接池）
            self.engine = create_engine(
                connection_url,
                poolclass=QueuePool,
                pool_size=self.db_config.pool_size,         # 常驻连接数
                max_overflow=self.db_config.max_overflow,   # 最大溢出连接数
                pool_pre_ping=True,          # 连接前测试（自动重连）
                pool_recycle=3600,              # 1小时回收连接（防止超时）
                echo=False,                  # 不打印 SQL（生产环境）
                echo_pool=False,                # 不打印连接池信息
                connect_args={
                    'connect_timeout': 10,  
                    'read_timeout': 30,
                    'write_timeout': 30
                }
            )

            # 创建会话工厂
            self.SessionLocal = sessionmaker(
                bind=self.engine,
                autoflush=False,
                autocommit=False,
                expire_on_commit=False
            )

            logger.info(f"🔗 数据库引擎已创建: {self.db_config.host}:{self.db_config.port}/{self.db_config.database}")

        except Exception as e:
            logger.error(f"❌ 初始化数据库引擎失败: {str(e)}")
            raise

    def _define_tables(self):
        """定义数据库表结构（用于 ORM 映射）"""
        # 会话表
        self.sessions_table = Table(
            'chat_sessions', self.metadata,
            Column('id', Integer, primary_key=True, autoincrement=True),
            Column('session_id', String(100), unique=True, nullable=False),
            Column('created_at', DateTime, default=func.now()),
            Column('updated_at', DateTime, default=func.now(), onupdate=func.now()),
            Column('user_id', String(100), nullable=True),
            Column('session_name', String(200), nullable=True),
            Column('status', Enum('active', 'archived', 'deleted'), default='active'),
            Index('idx_session_id', 'session_id'),  # 匹配 SQL
            Index('idx_created_at', 'created_at'),  # 匹配 SQL
            mysql_engine='InnoDB',
            mysql_charset='utf8mb4',
            mysql_collate='utf8mb4_unicode_ci'  # 添加 collation
        )        

        # 消息表
        self.messages_table = Table(
            'chat_messages', self.metadata,
            Column('id', BigInteger, primary_key=True, autoincrement=True),
            Column('session_id', String(100), ForeignKey('chat_sessions.session_id', ondelete='CASCADE'), nullable=False),
            Column('role', Enum('user', 'assistant', 'system'), nullable=False),
            Column('content', Text, nullable=False),
            Column('created_at', DateTime, default=func.now()),
            Column('metadata', JSON, nullable=True),
            Index('idx_session_id', 'session_id'),  # 匹配 SQL
            Index('idx_created_at', 'created_at'),  # 匹配 SQL
            mysql_engine='InnoDB',
            mysql_charset='utf8mb4',
            mysql_collate='utf8mb4_unicode_ci'
        )

        # 查询日志表
        self.query_logs_table = Table(
            'query_logs', self.metadata,
            Column('id', BigInteger, primary_key=True, autoincrement=True),
            Column('session_id', String(100), nullable=False),
            Column('question', Text, nullable=False),
            Column('answer', Text, nullable=False),
            Column('source_documents', JSON, nullable=True),
            Column('response_time_ms', Integer, nullable=True),
            Column('created_at', DateTime, default=func.now()),
            Index('idx_session_id', 'session_id'),
            Index('idx_created_at', 'created_at'),
            mysql_engine='InnoDB',
            mysql_charset='utf8mb4',
            mysql_collate='utf8mb4_unicode_ci'
        )

    def _test_connection(self):
        """测试数据库连接"""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
            pool_status = self.engine.pool.status()
            logger.info(f"🏊 连接池状态: {pool_status}")
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {str(e)}")
            raise

    @contextmanager
    def get_session(self) -> Session:
        """
        获取数据库会话（上下文管理器，自动管理事务）
        
        Yields:
            Session: SQLAlchemy 会话对象
            
        Example:
            with db_manager.get_session() as session:
                session.execute(...)
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"❌ 数据库事务失败: {str(e)}")
            raise
        finally:
            session.close()

    def get_pool_status(self) -> Dict:
        """
        获取连接池状态
        
        Returns:
            Dict: 连接池状态信息
        """
        if not self.engine:
            return {"status": "disabled"}

        pool = self.engine.pool
        return {
            "status": "active",
            "pool_size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkout(),
            "overflow": pool.overflow(),
            "total_connections": pool.size() + pool.overflow(),
            "raw_status": pool.status()
        }       

    def close_pool(self):
        """关闭连接池（应用关闭时调用）"""
        if self.engine:
            self.engine.dispose()
            logger.info("🔌 数据库连接池已关闭")

    # ================================
    # 会话管理
    # ================================

    def create_session(self, session_id: str, user_id: str = None, session_name: str = None):
        """
        创建新会话
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（可选）
            session_name: 会话名称（可选）
        """
        if not self.db_config or not self.db_config.enabled:
            return 

        try:
            with self.get_session() as session:
                stmt = text("""
                    INSERT INTO chat_sessions (session_id, user_id, session_name)
                    VALUES (:session_id, :user_id, :session_name)
                    ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP
               """)       
                session.execute(stmt, {
                    'session_id': session_id,
                    'user_id': user_id,
                    'session_name': session_name
               })
            logger.info(f"📝 会话已创建: {session_id}")
        except SQLAlchemyError as e:
            logger.error(f"创建会话失败: {str(e)}")

    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """
        获取会话信息
        
        Args:
            session_id: 会话ID
            
        Returns:
            Dict: 会话信息，如果不存在则返回 None
        """
        if not self.db_config or not self.db_config.enabled:
            return None

        try:
            with self.get_session() as session:
                stmt = text("SELECT * FROM chat_sessions WHERE session_id = :session_id")
                result = session.execute(stmt, {"session_id": session_id})
                row = result.fetchone()

                if row:
                    return dict(row._mapping)
                return None

        except SQLAlchemyError as e:
            logger.error(f"获取会话失败: {str(e)}")
            return None

    def list_session(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        列出所有活跃会话
        
        Args:
            limit: 限制数量
            offset: 偏移量
            
        Returns:
            List[Dict]: 会话列表
        """
        if not self.db_config or not self.db_config.enabled:
            return []

        try:
            with self.get_session() as session:
                stmt = text("""
                    SELECT * FROM chat_sessions
                    WHERE status = 'active'
                    ORDER BY updated_at DESC
                    LIMIT :limit OFFSET :offset
                """)
                result = session.execute(stmt, {'limit': limit, 'offset': offset})
                return [dict(row._mapping) for row in result.fetchall()]
        except SQLAlchemyError as e:
            logger.error(f"列出会话失败: {str(e)}")
            return []

    def delete_session(self, session_id: str, hard_delete: bool = False):
        """
        删除会话
        
        Args:
            session_id: 会话ID
            hard_delete: 是否硬删除（默认软删除）
        """
        if not self.db_config or not self.db_config.enabled:
            return

        try:
            with self.get_session() as session:
                if hard_delete:
                    stmt = text("DELETE FROM chat_sessions WHERE session_id = :session_id")
                else:
                    stmt = text("""
                        UPDATE chat_sessions
                        SET status = 'deleted'
                        WHERE session_id = :session_id
                    """)
                session.execute(stmt, {'session_id': session_id})
            logger.info(f"🗑️  会话已{'删除' if hard_delete else '标记删除'}: {session_id}")
        except SQLAlchemyError as e:
            logger.info(f"删除会话失败: {str(e)}")

    # ================================
    # 消息管理
    # ================================
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Dict = None):
        """
        添加聊天消息
        
        Args:
            session_id: 会话ID
            role: 角色（user/assistant/system）
            content: 消息内容
            metadata: 元数据（可选）
        """        
        if not self.db_config or not self.db_config.enabled:
            return

        try:
            with self.get_session() as session:
                stmt = text("""
                    INSERT INTO chat_messages (session_id, role, content, metadata)
                    VALUES (:session_id, :role, :content, :metadata)
                """)
                session.execute(stmt, {
                    'session_id': session_id,
                    'role': role,
                    'content': content,
                    'metadata': json.dumps(metadata) if metadata else None
                })
        except SQLAlchemyError as e:
            logger.error(f"添加消息失败: {str(e)}")

    def get_chat_history(self, session_id: str, limit: int = 50) -> List[Dict]:
        """
        获取聊天历史
        
        Args:
            session_id: 会话ID
            limit: 限制数量
            
        Returns:
            List[Dict]: 消息列表
        """
        if not self.db_config or not self.db_config.enabled:
            return []

        try:
            with self.get_session() as session:
                stmt = text("""
                    SELECT role, content, created_at, metadata
                    FROM chat_messages
                    WHERE session_id = :session_id
                    ORDER BY created_at ASC
                    LIMIT :limit
                """)
                result = session.execute(stmt, {'session_id': session_id, 'limit': limit})

                message = []
                for row in result.fetchall():
                    msg = dict(row._mapping)
                    # 解析 JSON 元数据
                    if msg.get('metadata'):
                        try:
                            msg['metadata'] = json.loads(msg['metadata'])
                        except:
                            pass
                    message.append(msg)

                return message
        except SQLAlchemyError as e:
            logger.error(f"获取聊天历史失败: {str(e)}")
            return []

    def clear_chat_history(self, session_id: str):
        """
        清空聊天历史
        
        Args:
            session_id: 会话ID
        """
        if not self.db_config or not self.db_config.enabled:
            return

        try:
            with self.get_session() as session:
                stmt = text("DELETE FROM chat_messages WHERE session_id = :session_id")
                result = session.execute(stmt, {'session_id': session_id}) 
                logger.info(f"🗑️  已清空 {result.rowcount} 条聊天历史: {session_id}")  
        except SQLAlchemyError as e:
                logger.error(f"清空聊天历史失败: {str(e)}")

    # ================================
    # 查询日志
    # ================================
    def log_query(
        self,
        session_id: str,
        question: str,
        answer: str,
        source_documents: List[Dict] = None,
        response_time_ms: int = None
    ):       
        """
        记录查询日志
        
        Args:
            session_id: 会话ID
            question: 问题
            answer: 答案
            source_documents: 来源文档
            response_time_ms: 响应时间（毫秒）
        """    
        if not self.db_config or not self.db_config.enabled:
            return

        try:
            with self.get_session() as session:
                stmt = text("""
                    INSERT INTO query_logs
                    (session_id, question, answer, source_documents, response_time_ms)
                    VALUES (:session_id, :question, :answer, :source_documents, :response_time_ms)
                """)
                session.execute(stmt,{
                    'session_id': session_id,
                    'question': question,
                    'answer': answer,
                    'source_documents': json.dumps(source_documents, ensure_ascii=False) if source_documents else None,
                    'response_time_ms': response_time_ms
                })
        except SQLAlchemyError as e:
            logger.error(f"记录查询日志失败: {str(e)}")

    def get_query_statistics(self, session_id: str = None, days: int = 7) -> Dict:
        """
        获取查询统计信息
        
        Args:
            session_id: 会话ID（可选，不指定则统计所有）
            days: 统计最近几天
            
        Returns:
            Dict: 统计信息
        """
        if not self.db_config or not self.db_config.enabled:
            return {}

        try:
            with self.get_session() as session:
                stmt = text("""
                    SELECT
                        COUNT(*) as total_queries,
                        AVG(response_time_ms) as avg_response_time,
                        MIN(response_time_ms) as min_response_time,
                        MAX(response_time_ms) as max_response_time
                    FROM query_logs
                    WHERE created_at >= DATE_SUB(NOW(), INTERVAL :days DAY)
                    AND (:session_id IS NULL OR session_id = :session_id)
                """)
                result = session.execute(stmt, {'days': days, 'session_id': session_id})

                row = result.fetchone()
                return dict(row._mapping) if row else {}
        except SQLAlchemyError as e:
            logger.error(f"获取统计信息失败: {str(e)}")
            return {}            

