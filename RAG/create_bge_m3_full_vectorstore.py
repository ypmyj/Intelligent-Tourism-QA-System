#!/usr/bin/env python3
"""
创建完整的BGE-M3向量数据库
使用所有可用的旅游数据
"""

import os
import sys
import time
from pathlib import Path
import pandas as pd
from langchain.docstore.document import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

def create_bge_m3_full_vectorstore():
    """创建完整的BGE-M3向量数据库"""

    print("开始创建BGE-M3向量数据库（完整版）...")
    print("=" * 80)

    try:
        # 1. 初始化BGE-M3模型
        print("正在初始化BGE-M3模型...")
        embedding = OllamaEmbeddings(
            model="bge-m3:latest",
            base_url="http://localhost:11434"
        )
        print("BGE-M3模型初始化成功")

        # 2. 读取所有旅游数据
        print("\n正在读取所有旅游数据...")
        data_path = Path("../data")
        documents = []
        total_docs = 0

        csv_files = list(data_path.glob("*.csv"))
        print(f"找到 {len(csv_files)} 个CSV文件")

        for csv_file in csv_files:
            try:
                print(f"处理文件: {csv_file.name}")
                df = pd.read_csv(csv_file, encoding='utf-8')
                city_name = csv_file.stem
                file_docs = 0

                for idx, row in df.iterrows():
                    # 构建文档内容
                    content_parts = []

                    if '名字' in row and pd.notna(row['名字']):
                        content_parts.append(f"景点名称: {row['名字']}")

                    if '介绍' in row and pd.notna(row['介绍']):
                        content_parts.append(f"景点介绍: {row['介绍']}")

                    if '地址' in row and pd.notna(row['地址']):
                        content_parts.append(f"地址: {row['地址']}")

                    if '开放时间' in row and pd.notna(row['开放时间']):
                        content_parts.append(f"开放时间: {row['开放时间']}")

                    if '门票' in row and pd.notna(row['门票']):
                        content_parts.append(f"门票价格: {row['门票']}")

                    if '小贴士' in row and pd.notna(row['小贴士']):
                        content_parts.append(f"游览贴士: {row['小贴士']}")

                    content = '\n'.join(content_parts)

                    if content.strip():
                        doc = Document(
                            page_content=content,
                            metadata={
                                'source': str(csv_file.name),
                                'city': city_name,
                                'name': row.get('名字', ''),
                                'row': idx
                            }
                        )
                        documents.append(doc)
                        file_docs += 1
                        total_docs += 1

                print(f"   处理了 {file_docs} 个文档")

            except Exception as e:
                print(f"处理文件 {csv_file.name} 失败: {str(e)}")
                continue

        print(f"总共处理了 {len(documents)} 个文档")

        if not documents:
            print("没有有效的文档，无法创建向量数据库")
            return False

        # 3. 创建BGE-M3向量数据库
        print(f"\n正在创建BGE-M3向量数据库...")
        start_time = time.time()

        # 删除旧的BGE-M3数据库
        bge_db_path = "./chroma_db_bge_m3"
        if os.path.exists(bge_db_path):
            import shutil
            print(f"删除旧的向量库: {bge_db_path}")
            shutil.rmtree(bge_db_path)

        # 创建新的向量数据库
        vectordb = Chroma.from_documents(
            documents=documents,
            embedding=embedding,
            persist_directory=bge_db_path,
            collection_name="tourism_docs_bge_m3"
        )

        end_time = time.time()
        print(f"向量数据库创建完成! 耗时: {end_time - start_time:.2f} 秒")

        # 4. 测试向量数据库
        print(f"\n测试BGE-M3向量数据库...")

        test_queries = ["乐山大佛门票", "成都熊猫基地地址", "峨眉山金顶", "九寨沟怎么去", "都江堰水利工程"]

        for query in test_queries:
            print(f"\n测试查询: {query}")
            try:
                # 使用相似度搜索
                results = vectordb.similarity_search_with_score(query, k=3)
                print(f"   找到 {len(results)} 个相关文档")

                for i, (doc, score) in enumerate(results):
                    content_preview = doc.page_content[:80].replace('\n', ' ')
                    city = doc.metadata.get('city', 'Unknown')
                    name = doc.metadata.get('name', 'Unknown')
                    print(f"   [{i+1}] 相似度: {score:.4f} | 城市: {city} | 景点: {name}")
                    print(f"       内容: {content_preview}...")

            except Exception as e:
                print(f"   查询失败: {str(e)}")

        print(f"\nBGE-M3向量数据库创建成功!")
        print(f"统计信息:")
        print(f"   - 文档数量: {len(documents)}")
        print(f"   - 存储路径: {os.path.abspath(bge_db_path)}")
        print(f"   - Embedding模型: bge-m3:latest")
        print(f"   - 创建耗时: {end_time - start_time:.2f} 秒")

        # 5. 提供配置建议
        print(f"\n【配置建议】:")
        print(f"要使用这个BGE-M3向量数据库，请修改 config.yaml:")
        print(f"   vectorstore:")
        print(f"     persist_directory: \"{bge_db_path}\"")
        print(f"     collection_name: \"tourism_docs_bge_m3\"")

        return True

    except Exception as e:
        print(f"创建失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_bge_m3_full_vectorstore()
    if success:
        print("\nBGE-M3向量数据库创建完成!")
        print("现在可以修改config.yaml中的向量数据库路径来测试BGE-M3效果")
    else:
        print("\n创建失败!")
        sys.exit(1)