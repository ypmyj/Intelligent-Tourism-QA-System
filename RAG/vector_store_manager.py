"""
vector_store_manager.py - 向量数据库管理模块
"""
import os
import logging
from typing import List, Optional, Dict, Tuple
from langchain.schema import Document
from langchain_community.vectorstores import Chroma
from langchain.embeddings.base import Embeddings
from rank_bm25 import BM25Okapi
import jieba
from utils import Config
from model_factory import create_embeddings
from model_factory import create_reranker

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """向量数据库管理器"""

    def __init__(self, config:Config, embedding: Embeddings = None):
        """
        初始化向量库管理器
        
        Args:
            config: 配置对象
            embedding: Embedding 模型（可选，不提供则自动创建）
        """
        self.config = config
        self.embedding = embedding or create_embeddings(config)
        self.vectorstore = None

        # 🆕 BM25 索引（用于混合检索）
        self.bm25_index = None
        # 保存文档用于 BM25 检索
        self.bm25_documents = []
        # 🆕 重排序模型
        self.reranker = create_reranker(config)
    

    def create_or_load_vectorstore(self, documents: List[Document] = None): 
        """
        创建或加载向量数据库
        
        Args:
            documents: 文档列表（用于创建新库）
            
        Returns:
            Chroma: 向量数据库实例
        """
        persist_dir = self.config.vectorstore.persist_directory
        collection_name = self.config.vectorstore.collection_name

        logger.info(f"初始化向量数据库: {persist_dir}")

        # 检查向量库是否已存在
        if os.path.exists(persist_dir):
            try:
                logger.info("🔍 发现现有向量数据库，尝试加载...")
                
                # 尝试加载现有向量库
                self.vectorstore = Chroma(
                    persist_directory=persist_dir,
                    embedding_function=self.embedding,
                    collection_name=collection_name
                )
                
                # 检查向量库是否有数据
                collection = self.vectorstore._collection
                doc_count = collection.count()
                
                if doc_count > 0:
                    logger.info(f"✅ 成功加载现有向量数据库，包含 {doc_count} 个文档")
                    
                    # 重建 BM25 索引（如果启用了混合检索）
                    if self.config.retrieval.hybrid_search.enabled:
                        self._build_bm25_from_vectorstore()
                    
                    return self.vectorstore
                else:
                    logger.warning("⚠️ 向量库为空，将重新创建")
                    
            except Exception as e:
                logger.warning(f"⚠️ 加载现有向量库失败: {str(e)}，将重新创建")

        # 创建新的向量数据库
        logger.info("🔨 创建新的向量数据库...")
        
        if documents is None:
            raise ValueError("创建新向量库时必须提供 documents 参数")

        # 如果目录存在但加载失败，先删除旧数据（处理文件锁定）
        if os.path.exists(persist_dir):
            import shutil
            import time
            logger.info(f"🗑️ 删除旧向量库: {persist_dir}")

            # 尝试多次删除以处理文件锁定问题
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    shutil.rmtree(persist_dir)
                    logger.info(f"✅ 成功删除旧向量库 (尝试 {attempt + 1}/{max_retries})")
                    break
                except PermissionError as e:
                    if attempt < max_retries - 1:
                        logger.warning(f"⚠️ 删除失败，等待2秒后重试... (尝试 {attempt + 1}/{max_retries})")
                        time.sleep(2)
                    else:
                        logger.error(f"❌ 无法删除旧向量库，尝试使用时间戳目录")
                        # 使用时间戳创建新目录
                        import datetime
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        persist_dir = f"{persist_dir}_{timestamp}"
                        logger.info(f"📁 使用新目录: {persist_dir}")
                        break

        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embedding,
            persist_directory=persist_dir,
            collection_name=collection_name,
            collection_metadata={"hnsw:space": self.config.vectorstore.distance_metric}
        )

        logger.info(f"✅ 已创建新向量数据库，包含 {len(documents)} 个文档")

        # 🆕 构建 BM25 索引
        if self.config.retrieval.hybrid_search.enabled:
            self._build_bm25_index(documents)
        return self.vectorstore

    def _build_bm25_index(self, documents: List[Document]):
        """
        构建 BM25 索引
        
        Args:
            documents: 文档列表
        """
        logger.info("🔨 正在构建 BM25 索引...")
        self.bm25_documents = documents

        # 对文档内容进行分词
        tokenized_corpus = [list(jieba.cut(doc.page_content)) for doc in documents] 
        self.bm25_index =  BM25Okapi(tokenized_corpus)
        logger.info(f"✅ BM25 索引构建完成，包含 {len(documents)} 个文档")

    def _build_bm25_from_vectorstore(self):
        """从已加载的向量库重建 BM25 索引"""
        try:
            logger.info("🔨 从向量库重建 BM25 索引...")
            #获取所有文档
            all_docs = self.vectorstore.get()

            # 检查文档是否为空
            if not all_docs or not all_docs.get('documents'):
                logger.warning("⚠️ 向量库中没有文档，跳过 BM25 索引构建")
                return

            # 重建 Document 对象
            documents = []
            for i, content in enumerate(all_docs['documents']):
                # 跳过空内容
                if not content or not content.strip():
                    continue
                metadata = all_docs['metadatas'][i] if 'metadatas' in all_docs else {}
                documents.append(Document(page_content=content, metadata=metadata))

            # 检查是否有有效文档
            if not documents:
                logger.warning("⚠️ 没有有效文档，跳过 BM25 索引构建")
                return

            self._build_bm25_index(documents)

        except Exception as e:
            logger.warning(f"❌ BM25 索引重建失败: {e}")   
    
    def add_document(self, documents: List[Document]):
        """
        向现有向量库添加文档
        
        Args:
            documents: 要添加的文档列表
        """
        if self.vectorstore is None:
            raise ValueError("向量库未初始化，请先调用 create_or_load_vectorstore()")

        logger.info(f"向向量库添加 {len(documents)} 个文档...")
        self.vectorstore.add_documents(documents)
        self.vectorstore.persist()

        # 🆕 更新 BM25 索引
        if self.config.retrieval.hybrid_search.enabled:
            self.bm25_documents.extend(documents)
            self._build_bm25_index(self.bm25_documents)        
        logger.info("✅ 文档添加完成并已持久化")

    def delete_collection(self):
        """删除向量库集合"""
        if self.vectorstore is not None:
            self.vectorstore.delete_collection()
            self.vectorstore = None
            self.bm25_index = []
            logger.info("✅ 向量库集合已删除")

    def _bm25_search(self, query: str, k: int = 20) -> List[Tuple[Document, float]]:
        """
        BM25 检索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            List[Tuple[Document, float]]: (文档, BM25分数) 列表
        """
        if self.bm25_index is None:
            raise ValueError("BM25 索引未初始化")

        # 查询分词
        tokenized_query = list(jieba.cut(query))

        # BM25 检索
        scores = self.bm25_index.get_scores(tokenized_query)

        # 获取 top-k 结果
        top_indices = scores.argsort()[-k:][::-1]

        return [(self.bm25_documents[i], scores[i]) for i in top_indices]
   
    def _hybrid_search(self, query: str , k: int = 5) -> List[Document]:
        """
        混合检索（向量检索 + BM25）
        
        Args:
            query: 查询文本
            k: 最终返回的结果数量
            
        Returns:
            List[Document]: 混合检索结果
        """
        hybrid_config = self.config.retrieval.hybrid_search
        initial_k = hybrid_config.top_k

        # 1. 向量检索
        vector_results = self.vectorstore.similarity_search_with_score(query, k=initial_k)
        vector_docs = {id(doc): (doc, score) for doc, score in vector_results}

        # 2. BM25 检索
        bm25_results = self._bm25_search(query, k=initial_k)

        # 3. 分数归一化和融合
        # 归一化向量分数（距离越小越好，转换为相似度） 
        if vector_results: 
            max_vector_score = max([score for _, score in vector_results]) if vector_results else 1.0
            min_vector_score = min([score for _, score in vector_results]) if vector_results else 0.0

            if max_vector_score == min_vector_score:
                normalized_vector = {
                    id(doc): (doc, 1.0)
                    for doc, score in vector_results
                }
            else:
                normalized_vector = {
                    id(doc): (doc, (score - min_vector_score) / (max_vector_score - min_vector_score))
                    for doc, score in vector_results
                }
        else:
            normalized_vector = {}

        # 归一化 BM25 分数（分数越大越好）
        if bm25_results:
            max_bm25_score = max([score for _, score in bm25_results])
            min_bm25_score = min([score for _, score in bm25_results]) if bm25_results else 0.0

            if max_bm25_score == min_bm25_score:
                normalized_bm25 = {
                    id(doc): (doc, 1.0)
                    for doc, score in bm25_results
                }
            else:
                normalized_bm25 = {
                    id(doc): (doc, (score - min_bm25_score) / (max_bm25_score - min_bm25_score))
                    for doc, score in bm25_results
                }
        else:
            normalized_bm25 = {}

        #4. 融合分数
        all_doc_ids = set(normalized_vector.keys()) | set(normalized_bm25.keys())
        fused_results = []

        vector_weight = hybrid_config.vector_weight
        bm25_weight = hybrid_config.bm25_weight

        for doc_id in all_doc_ids:
            doc_vector, score_vector = normalized_vector.get(doc_id, (None, 0.0))
            doc_bm25, score_bm25 = normalized_bm25.get(doc_id, (None, 0.0))

            doc = doc_vector if doc_vector else doc_bm25

            # 加权融合
            fused_score = vector_weight * score_vector + bm25_weight * score_bm25
            fused_results.append((doc, fused_score))

        # 5. 按融合分数排序并返回 top-k
        fused_results.sort(key=lambda x: x[1], reverse=True)

        return [doc for doc, _ in fused_results[:k]]

    def _rerank(self, query: str, documents: List[Document], top_n: int = 5) -> List[Document]:
        """
        重排序
        
        Args:
            query: 查询文本
            documents: 候选文档列表
            top_n: 返回的文档数量
            
        Returns:
            List[Document]: 重排序后的文档
        """
        if self.reranker is None or not documents:
            return documents[:top_n] 

        # 构造查询-文档对
        pairs = [[query, doc.page_content] for doc in documents]

        # 计算重排序分数
        scores = self.reranker.predict(pairs)

        # 按分数排序
        doc_score_pairs = list(zip(documents, scores))
        doc_score_pairs.sort(key=lambda x: x[1], reverse=True)

        # 获取配置的分数阈值和最少返回数量
        score_threshold = self.config.reranker.score_threshold
        min_results = self.config.reranker.min_results

        filtered_results = []
        below_threshold_count = 0

        for doc, score in doc_score_pairs[:top_n]:
            # 将分数存储到文档的 metadata 中
            doc.metadata['rerank_score'] = float(score)

            if score >= score_threshold:
                filtered_results.append((doc, score))
            else:
                below_threshold_count +=1

        if len(filtered_results) < min_results:
            logger.warning(
                    f"⚠️ 过滤后仅剩 {len(filtered_results)} 个结果（阈值={score_threshold}），"
                    f"补充至 {min_results} 个"
                )   
            filtered_results = doc_score_pairs[:min_results]
                # 更新 metadata
            for doc, score in filtered_results:
                doc.metadata['rerank_score'] = float(score)
                            # 日志输出
        if filtered_results:
            top_scores = [round(s, 4) for _, s in filtered_results]
            logger.info(
                    f"✅ 重排序完成: 返回 {len(filtered_results)} 个结果 "
                    f"(过滤掉 {below_threshold_count} 个低分), "
                    f"分数: {top_scores}"
                )
        else:
            logger.warning("⚠️ 重排序后无结果（所有文档分数过低）") 

                 

        logger.info(f"🔄 重排序完成，Top-{top_n} 分数: {[round(s, 4) for _, s in doc_score_pairs[:top_n]]}")
        return [doc for doc, _ in doc_score_pairs[:top_n]]

    def hybrid_search_with_rerank(
        self, 
        query: str, 
        top_k: int = None,
        filters: Optional[Dict] = None
    ) -> List[Document]:
        """
        混合检索 + 重排序（主接口）
        
        Args:
            query: 查询文本
            top_k: 最终返回数量
            filters: 元数据过滤条件
            
        Returns:
            List[Document]: 最终检索结果
        """
        if self.vectorstore is None:
            raise ValueError("向量库未初始化")
        
        top_k = top_k or self.config.retrieval.top_k

        # Step 1: 混合检索（或普通检索）
        if self.config.retrieval.hybrid_search.enabled and self.bm25_index:
           logger.info(f"🔍 使用混合检索 (Vector + BM25)...")
           hybrid_k = self.config.retrieval.hybrid_search.top_k
           candidates = self._hybrid_search(query, k = top_k * 2)
        else:
            logger.info(f"🔍 使用向量检索...")
            candidates = self.vectorstore.similarity_search(query, k=top_k * 2)            

        # Step 2: 元数据过滤
        if filters:
            candidates = [
                doc for doc in candidates
                if all(doc.metadata.get(k) == v for k, v in filters.items())
            ]
            logger.info(f"📊 过滤后剩余 {len(candidates)} 个候选文档")

        # Step 3: 重排序
        if self.config.reranker.enabled and self.reranker:
            rerank_top_n = self.config.reranker.top_n
            final_results = self._rerank(query, candidates, top_n=rerank_top_n)
        else:
            final_results = candidates[:top_k]
        return final_results

    def get_retriever(self, search_type: str = None, top_k: int =None ):
        """
        获取检索器（兼容接口）
        
        Args:
            search_type: 检索类型
            top_k: 召回数量
            
        Returns:
            Retriever: 检索器实例
        """
        if self.vectorstore is None:
            raise ValueError("向量库未初始化")

        search_type = search_type or self.config.retrieval.search_type
        top_k = top_k or self.config.retrieval.top_k

        search_kwargs = {"k": top_k}
        if self.config.retrieval.score_threshold:
            search_kwargs['score_threshold'] = self.config.retrieval.score_threshold

        return self.vectorstore.as_retriever(
            search_type=search_type,
            search_kwargs=search_kwargs
        ) 

    def similarity_search(self, query: str, k: int = None) -> List[Document]:
        """
        相似度搜索（如果启用则使用混合检索+重排序）
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            List[Document]: 搜索结果
        """
        k = k or self.config.retrieval.top_k
        
        # 如果启用混合检索或重排序，使用增强版检索
        if (self.config.retrieval.hybrid_search.enabled or 
            self.config.reranker.enabled):
            return self.hybrid_search_with_rerank(query, top_k=k)
        else:
            # 否则使用标准向量检索
            return self.vectorstore.similarity_search(query, k=k)