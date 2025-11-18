"""
document_processor.py - 文档加载、清洗和切割模块
"""

import os
import logging
import re
from typing import List
from pathlib import Path
from collections import Counter
import pandas as pd

from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, DirectoryLoader
from utils import Config
logger = logging.getLogger(__name__)

class DocumentProcessor:
    """文档处理器 - 负责文档加载、清洗和切割"""

    def __init__(self, config: Config):
        """
        初始化文档处理器
        
        Args:
            config: 配置对象
        """
        self.config = config
        self.text_splitter = self._create_text_splitter()

    def _create_text_splitter(self) -> RecursiveCharacterTextSplitter:
        """
        创建文本分割器
        
        Returns:
            RecursiveCharacterTextSplitter: 文本分割器实例
        """          
        return RecursiveCharacterTextSplitter(
            chunk_size = self.config.text_splitter.chunk_size,
            chunk_overlap= self.config.text_splitter.chunk_overlap,
            length_function=len,
            separators=self.config.text_splitter.separators
        )

    def load_documents(self) -> List[Document]:
        """
        加载文档（支持目录加载和示例文档）
        优先加载 CSV 文件（旅游景点数据）
        
        Returns:
            List[Document]: 加载的文档列表
        """
        doc_path = self.config.documents.path

        if os.path.isdir(doc_path):
            csv_files = list(Path(doc_path).glob("*.csv"))
            if csv_files:
                logger.info(f"📂 发现 {len(csv_files)} 个 CSV 文件，使用 CSV 加载器")
                return self.load_all_csv_files(doc_path)

            # 否则使用原有的文本文件加载器
            logger.info(f"从目录加载文本文档: {doc_path}")
            loader = DirectoryLoader(
                doc_path,
                glob=self.config.documents.glob_pattern,
                loader_cls=TextLoader,
                loader_kwargs={'encoding': self.config.documents.encoding}
            )
            documents = loader.load()
        else:
            logger.info("使用示例文档")
            documents = [
                Document(
                    page_content=doc.content,
                    metadata=doc.metadata
                )
                for doc in self.config.sample_documents
            ]

        logger.info(f"已加载 {len(documents)} 个文档")
        return documents

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """
        分割文档为小块
        
        注意：对于 CSV 景点数据，每个景点已经是一个完整的文档块，
        通常不需要再分割。可以根据需要决定是否分割。
        
        Args:
            documents: 原始文档列表
            
        Returns:
            List[Document]: 分割后的文档块列表
        """
        # 🔍 检查是否是景点数据（通过 metadata 判断）
        if documents and documents[0].metadata.get('type') == '景点信息':
            logger.info("✅ 检测到景点数据，跳过文本分割（每个景点已是完整文档块）")
            return documents

        logger.info("开始分割文档...")
        splits = self.text_splitter.split_documents(documents)     
        logger.info(f"已分割为 {len(splits)} 个文本块")   
        return splits

    def process_document(self) -> List[Document]:
        """
        完整的文档处理流程：加载 -> 分割
        
        Returns:
            List[Document]: 处理后的文档块列表
        """
        documents = self.load_documents()
        splits = self.split_documents(documents)
        return splits

    # ================================
    # 🆕 CSV 景点数据处理（核心功能）
    # ================================        

    @staticmethod
    def clean_text(text) -> str:
        """
        清理文本中的多余空白和换行
        
        Args:
            text: 原始文本
            
        Returns:
            str: 清理后的文本
        """
        if pd.isna(text):
            return ""

        text = str(text)
        # 移除多余的空行
        text = re.sub(r'\n\s*\n+', '\n', text)
        # 移除行首行尾空白  
        text = text.strip()
        # 移除 CSV 中的 "地址:" 等标签（如果存在）
        text = re.sub(r'^(地址|电话|开放时间):\s*', '', text, flags=re.MULTILINE)

        return text

    def load_single_csv(self, csv_path: Path) ->List[Document]:
        """
        从单个 CSV 文件加载景点数据
            
        Args:
            csv_path: CSV 文件路径
                
        Returns:
            List[Document]: 景点文档列表
        """  
        city_name = csv_path.stem

        try:
            df = pd.read_csv(
                csv_path,
                encoding='utf-8',
                quotechar='"',
                skipinitialspace=True,
                on_bad_lines='skip'
            )

            documents = []

            for idx, row in df.iterrows():
                # 跳过空行或无效数据
                if pd.isna(row.get('名字')) or str(row.get('名字')).strip() == '':
                    continue

                # 构造结构化文本内容
                doc = self._build_scenic_document(row, city_name)
                if doc:
                    documents.append(doc)

            logger.info(f"   ✅ {city_name}: 成功加载 {len(documents)} 个景点")
            return documents
        except Exception as e:
            logger.error(f"   ❌ {city_name}: 加载失败 - {str(e)}")
            return []
    def _build_scenic_document(self, row: pd.Series, city_name:str) -> Document:
        """
        将一行景点数据构造成语义完整的 Document
        
        Args:
            row: DataFrame 的一行数据
            city_name: 城市名称
            
        Returns:
            Document: 景点文档对象
        """
        try:
            # 1. 提取基本信息
            scenic_name = self.clean_text(row.get('名字', ''))                      
            if not scenic_name:
                return None

            # 2. 构造结构化文本内容
            content_parts = []     

            # 【景点名称】
            content_parts.append(f"【景点名称】{scenic_name}")

            # 【所属城市】（重要：用于城市过滤）
            content_parts.append(f"【所属城市】{city_name}")

            # 【地址】
            address = self.clean_text(row.get('地址', ''))       
            if address:
                content_parts.append(f"【地址】{address}")      

             # 【开放时间】
            opening_hours = self.clean_text(row.get('开放时间', '')) 
            if opening_hours:
                content_parts.append(f"【开放时间】{opening_hours}")

            # 【门票】
            ticket = self.clean_text(row.get('门票', ''))
            if ticket:
                content_parts.append(f"【门票】{ticket}")

            # 【建议游玩时间】
            play_time = self.clean_text(row.get('建议季节', ''))
            if play_time:
                content_parts.append(f"【建议游玩时间】{play_time}")

            # 【最佳季节】  
            season = self.clean_text(row.get('建议游玩时间', ''))   
            if season:
                content_parts.append(f"【最佳季节】{season}")

            # 【景点介绍】（核心内容，保留较多）
            intro = self.clean_text(row.get('介绍', ''))       
            if intro:
                content_parts.append(f"【景点介绍】{intro}")           

            # 【小贴士】
            tips = self.clean_text(row.get('小贴士', ''))     
            if tips:
                content_parts.append(f"【小贴士】{tips}")     

            # 【评分】
            rating = row.get('评分', '')          
            if not pd.isna(rating) and rating !='':
                content_parts.append(f"【景点评分】{rating}")

            # 3. 组合完整内容（使用双换行分隔各部分）
            full_content = "\n\n".join(content_parts) 

            # 4. 构造元数据（Metadata）- 用于过滤和展示
            metadata = {
                "source":  f"{city_name}旅游景点",
                "city": city_name,
                "name": scenic_name,
                "type": "景点信息",
                "province": "四川省",
            }                  

            # 添加有值的元数据字段        
            if not pd.isna(rating) and rating != '':
                try:
                    metadata['rating'] = float(rating)
                except: metadata['rating'] = str(rating)

            if address:
                metadata['address'] = address
            if ticket:
                metadata['ticket'] = ticket
            if season:
                metadata['best_season'] = season
            if play_time:
                metadata['play_time'] = play_time
            
            #添加链接
            url = row.get('链接', '')
            if not pd.isna(url) and url:
                metadata['url'] = str(url)
                
            image_url = row.get('图片链接', '')
            if not pd.isna(image_url) and image_url:
                metadata['image_url'] = str(image_url)

            page = row.get('Page', '')
            if not pd.isna(page) and page:
                metadata['page'] = str(page)

            return Document(
                page_content=full_content,
                metadata=metadata
            )

        except Exception as e:
            logger.error(f"构造景点文档失败: {str(e)}")
            return None

    def load_all_csv_files(self, data_dir:str):
        """
        从目录中加载所有 CSV 文件（所有城市的景点数据）
        
        Args:
            data_dir: 数据目录路径
            
        Returns:
            List[Document]: 所有景点的文档列表
        """
        all_documents = []

        data_path = Path(data_dir)
        csv_files = sorted([f for f in data_path.glob("*.csv") 
                           if not f.name.endswith('.backup')])

        logger.info(f"📂 发现 {len(csv_files)} 个城市 CSV 文件")      
        logger.info(f"{'='*60}")

        for csv_file in csv_files:
            logger.info(f"🏙️  正在处理: {csv_file.name}")
            documents = self.load_single_csv(csv_file)
            all_documents.extend(documents)

        logger.info(f"{'='*60}")
        logger.info(f"🎉 总计成功加载 {len(all_documents)} 个景点数据")

        # 统计各城市景点数量
        if all_documents:
            city_counts = Counter([doc.metadata['city'] for doc in all_documents])
            logger.info(f"\n📊 各城市景点统计（Top 10）：")
            for city, count in city_counts.most_common(10):
                logger.info(f" {city}: {count} 个景点")       

        logger.info(f"{'='*60}\n")
        return all_documents

    def unpata_text_splitter_config(
            self,
            chunk_size: int = None,
            chunk_overlap: int = None,
            separators: List[str] = None
        ):
        """
        动态更新文本分割器配置
        
        Args:
            chunk_size: 新的块大小
            chunk_overlap: 新的重叠大小
            separators: 新的分隔符列表
        """
        if chunk_size is not None:
            self.config.text_splitter.chunk_size = chunk_size
        if chunk_overlap is not None:
            self.config.text_splitter.chunk_overlap = chunk_overlap
        if separators is not None:
            self.config.text_splitter.separators = separators

        # 重新创建分割器
        self.text_splitter = self._create_text_splitter()
        logger.info("✅ 文本分割器配置已更新")      

def previes_csv_document(csv_path: str, num_samples: int = 3):
    """
    预览 CSV 文件中的景点文档构造效果
    
    Args:
        csv_path: CSV 文件路径
        num_samples: 预览的样本数量
    """
    from utils import Config

    config = Config()
    processor = DocumentProcessor(config)
    documents = processor.load_single_csv(Path(csv_path))

    print(f"\n{'='*80}")
    print(f"📄 CSV 文件: {csv_path}")
    print(f"📊 总计景点数: {len(documents)}")
    print(f"{'='*80}\n")

    for i, doc in enumerate(documents[:num_samples]):
        print(f"\n{'─'*80}")
        print(f"📍 景点 {i+1}: {doc.metadata['name']}")
        print(f"{'─'*80}")
        print(f"\n【文档内容】\n")
        print(doc.page_content[:600] + "..." if len(doc.page_content) > 600 else doc.page_content)
        print(f"\n【元数据】")
        for key, value in doc.metadata.items():
            print(f"  {key}: {value}")
        print()

if __name__ == "__main__":
    # 测试代码
    print("🧪 测试 CSV 文档处理器\n")
    from utils import Config
    config = Config()
    processor = DocumentProcessor(config)
    
    all_docs = processor.load_all_csv_files(r"D:\my_open_source_project\Intelligent Tourism Q&A System\data")
    
    print(f"\n✅ 测试完成！共加载 {len(all_docs)} 个景点文档")                        