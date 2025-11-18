"""
utils.py - 配置管理和通用工具
"""
from dataclasses import dataclass, field
from email import charset
from gc import enable
from typing import Dict, List, Optional
from pathlib import Path
import yaml
import logging
# ================================
# 配置类 - 统一管理所有配置参数
# ================================
@dataclass
class APIConfig:
    """API配置参数"""
    dashscope_api_key: str
    ollama_base_url: str
    base_url: str
    host: str
    port: int

@dataclass
class EmbeddingConfig:
    """Embedding 模型配置"""
    provider: str  # dashscope, ollama, huggingface
    model_name: str

@dataclass
class LLMConfig:
    """LLM 对话模型配置"""
    provider: str  # tongyi, ollama
    model_name: str
    temperature: float
    max_tokens: int

@dataclass
class ModelConfig:
    """模型配置"""
    embedding: EmbeddingConfig
    llm: LLMConfig

@dataclass
class VectorStoreConfig:
    """向量数据库配置"""
    type: str
    persist_directory: str
    collection_name: str
    distance_metric: str = "cosine" 


@dataclass
class HybridSearchConfig:
    """混合检索配置"""
    enabled: bool
    bm25_weight: float
    vector_weight: float
    top_k: int


@dataclass
class RetrievalConfig:
    """检索配置"""
    search_type: str  # similarity, mmr
    top_k: int  # 召回文档数量
    score_threshold: Optional[float] = None
    hybrid_search: HybridSearchConfig = None

@dataclass
class TextSplitterConfig:
    """文本分割配置"""
    chunk_size: int
    chunk_overlap: int
    separators: List[str] = field(default_factory=list)

@dataclass
class RerankerConfig:
    """重排序配置"""
    enabled: bool
    provider: str
    model_path: str = None  # 兼容旧配置
    model_name: str = None  # 新的轻量级模型名称
    top_n: int = 5
    device: str = "cpu"
    score_threshold: float = 0.7
    min_results: int = 1

@dataclass
class DocumentsConfig:
    """文档加载配置"""
    path: str
    glob_pattern: str
    encoding: str

@dataclass
class PromptsConfig:
    """提示词配置"""
    qa_template: str
    system_prompt: str

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str
    format: str

@dataclass
class SampleDocument:
    """示例文档"""
    content: str
    metadata: Dict[str, str]

@dataclass
class DataBaseConfig:
    """数据库配置"""
    enabled: bool
    type: str
    host: str
    port: int
    database: str
    user: str
    password: str
    charset: str = "utf8mb4"
    pool_size: int = 10
    max_overflow: int = 20


class Config:
    """主配置类 - 加载并管理所有配置"""
    def __init__(self, config_path: str = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，默认为当前目录下的 config.yaml
        """
        if config_path is None:
            config_path = Path(__file__).parent / "config.yaml"

        self.config_path = config_path
        self._load_config()

    def _load_config(self):
        """从yaml文件中加载配置"""
        with open(self.config_path, 'r',encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
        # API 配置
        self.api = APIConfig(**config_data['api'])

        # 模型配置
        self.model = ModelConfig(
            embedding=EmbeddingConfig(**config_data['model']['embedding']),
            llm=LLMConfig(**config_data['model']['llm'])
        )

        # 向量数据库配置
        self.vectorstore = VectorStoreConfig(**config_data['vectorstore'])

        # 检索配置（修改第 130 行）
        retrieval_data = config_data['retrieval']
        self.retrieval = RetrievalConfig(
            search_type=retrieval_data['search_type'],
            top_k=retrieval_data['top_k'],
            score_threshold=retrieval_data.get('score_threshold'),
            hybrid_search=HybridSearchConfig(**retrieval_data['hybrid_search'])  # 🆕
            )
        # 文本分割配置
        self.text_splitter = TextSplitterConfig(**config_data['text_splitter'])

        # 🆕 添加这两行 - 重排序配置
        self.reranker = RerankerConfig(**config_data['retrieval']['reranker'])

        # 文档配置
        self.documents = DocumentsConfig(**config_data['documents'])

        # 提示词配置
        self.prompts = PromptsConfig(**config_data['prompts'])

        # 日志配置
        self.logging = LoggingConfig(**config_data['logging'])

        #示例文档
        self.sample_documents = [
            SampleDocument(**doc) for doc in config_data['sample_documents']
        ]

        # 数据库配置
        if 'database' in config_data:
            self.database = DataBaseConfig(**config_data['database'])
        else:
            self.database = None


    def reload(self):
        """重新加载配置"""
        self._load_config()

    def get_embedding_provider(self):
        """获取 Embedding 提供商名称"""
        return f"{self.model.embedding.provider}/{self.model.embedding.model_name}"

    def get_llm_provider(self):
        """获取 LLM 提供商名称"""
        return f"{self.model.llm.provider}/{self.model.llm.model_name}"

           
#加载全局配置
CONFIG = Config()

# 配置日志
logging.basicConfig(
    level=getattr(logging, CONFIG.logging.level),
    format=CONFIG.logging.format
)

logger = logging.getLogger(__name__)