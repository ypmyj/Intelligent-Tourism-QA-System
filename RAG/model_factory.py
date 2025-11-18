"""
model_factory.py - 模型创建工厂（Embedding + LLM）
"""
import logging
import re
import jieba
from dataclasses import dataclass
from typing import List, Tuple
from langchain_community.embeddings import DashScopeEmbeddings, OllamaEmbeddings
from langchain_community.llms import Tongyi, Ollama
from utils import Config

logger = logging.getLogger(__name__)


def create_embeddings(config: Config):
    """
    根据配置创建 Embedding 模型
    
    Args:
        config: 配置对象
        
    Returns:
        Embeddings: Embedding 模型实例
    """
    provider = config.model.embedding.provider
    model_name = config.model.embedding.model_name

    logger.info(f"创建 Embedding 模型: {provider} - {model_name}")
    
    if provider == 'dashscope':
        return DashScopeEmbeddings(
            model=model_name,
            dashscope_api_key=config.api.dashscope_api_key
        )
    elif provider == 'ollama':
        ollama_url = getattr(config.api, 'ollama_base_url')
        logger.info(f"  → Ollama URL: {ollama_url}")
        return OllamaEmbeddings(
            model=model_name,
            base_url=ollama_url
        )
    else:
        raise ValueError(f"不支持的 Embedding 提供商: {provider}")


def create_llm(config: Config):
    """
    根据配置创建 LLM 模型
    
    Args:
        config: 配置对象
        
    Returns:
        LLM: LLM 模型实例
    """
    provider = config.model.llm.provider
    model_name = config.model.llm.model_name

    logger.info(f"创建 LLM 模型: {provider} - {model_name}")

    if provider == "tongyi":
        return Tongyi(
            model_name=model_name,
            temperature=config.model.llm.temperature,
            max_tokens=config.model.llm.max_tokens,
            dashscope_api_key=config.api.dashscope_api_key
        )
    elif provider == 'ollama':
        ollama_url = getattr(config.api, 'ollama_base_url')
        return Ollama(
            model=model_name,
            temperature=config.model.llm.temperature,
            base_url=ollama_url
        )
    else:
        raise ValueError(f"不支持的 LLM 提供商: {provider}")

def create_reranker(config: Config):
    """
    根据配置创建 Rerank 模型（使用轻量级方案，无需 torch）

    Args:
        config: 配置对象

    Returns:
        CustomReranker: 自定义Rerank模型实例，失败返回 None
    """
    if not config.reranker.enabled:
        logger.info("Rerank 功能未启用")
        return None
    try:
        reranker_config = config.reranker
        provider = getattr(reranker_config, 'provider', 'simple')
        model_name = getattr(reranker_config, 'model_name', None)

        logger.info(f"🔄 创建 Rerank 模型: {provider}")
        logger.info(f"  → 模型: {model_name or 'simple_keyword_reranker'}")

        # 使用基于关键词匹配的轻量级重排序方案
        if provider == 'simple' or provider == 'keyword':
            logger.info("  ✅ 使用轻量级关键词重排序模型（无需 torch）")
            return SimpleReranker()

        # 如果指定了其他提供商，默认回退到简单方案
        else:
            logger.warning(f"  ⚠️ 不支持的 Rerank 提供商: {provider}，使用轻量级方案")
            return SimpleReranker()

    except Exception as e:
        logger.error(f"❌ Rerank 模型创建失败: {e}", exc_info=True)
        logger.warning("将继续运行，但不使用重排序功能")
        return None


@dataclass
class SimpleReranker:
    """轻量级关键词重排序器，无需 torch 依赖"""

    def predict(self, pairs: List[Tuple[str, str]]) -> List[float]:
        """
        预测查询-文档对的相关性分数（基于关键词匹配和语义相似度）

        Args:
            pairs: 查询-文档对列表 [[query, doc1], [query, doc2], ...]

        Returns:
            scores: 相关性分数列表（0-1之间）
        """
        scores = []

        for query, doc in pairs:
            # 基础分数
            score = 0.0

            # 1. 精确匹配（最高权重）
            if query.lower() in doc.lower():
                score += 0.4

            # 2. 关键词匹配（使用jieba分词支持中文）
            query_words = set(jieba.cut(query.lower()))
            doc_words = set(jieba.cut(doc.lower()))

            if query_words:
                # 计算交集比例
                common_words = query_words & doc_words
                keyword_ratio = len(common_words) / len(query_words)
                score += keyword_ratio * 0.3

            # 3. 长度惩罚（过短文档降权）
            doc_length = len(doc.strip())
            if doc_length < 50:
                score *= 0.8
            elif doc_length > 1000:
                score *= 0.9

            # 4. 查询词在文档中的位置（越靠前越好）
            first_occurrence = doc.lower().find(query.lower())
            if first_occurrence != -1:
                position_score = 1.0 - (first_occurrence / len(doc))
                score += position_score * 0.2

            # 5. 部分匹配奖励
            partial_matches = 0
            for word in query_words:
                if any(word in doc_word for doc_word in doc_words):
                    partial_matches += 1
            if query_words:
                partial_ratio = partial_matches / len(query_words)
                score += partial_ratio * 0.1

            # 确保分数在 0-1 之间
            score = min(max(score, 0.0), 1.0)
            scores.append(score)

        return scores


@dataclass
class CustomReranker:
    """向后兼容的 Reranker 类，实际使用 SimpleReranker"""

    def __init__(self, model=None, tokenizer=None, device='cpu'):
        """兼容性构造函数"""
        self.simple_reranker = SimpleReranker()

    def predict(self, pairs):
        """委托给 SimpleReranker"""
        return self.simple_reranker.predict(pairs)