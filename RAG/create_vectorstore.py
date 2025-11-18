"""
create_vectorstore.py - 向量数据库创建脚本
专门用于创建RAG系统的向量数据库
"""
import os
import sys
import time
import logging
from pathlib import Path
from typing import List
from datetime import datetime

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

from utils import Config
from model_factory import create_embeddings, create_reranker
from document_processor import DocumentProcessor
from vector_store_manager import VectorStoreManager

# ================================
# 日志配置
# ================================

def setup_logging():
    """配置日志"""
    log_filename = f"vectorstore_creation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    # 设置控制台输出编码
    if sys.platform == 'win32':
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer)
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

# ================================
# 主要功能函数
# ================================

def check_existing_vectorstore(persist_dir: str, force_recreate: bool = False) -> bool:
    """
    检查现有向量数据库

    Args:
        persist_dir: 向量数据库存储目录
        force_recreate: 是否强制重新创建

    Returns:
        bool: 是否需要重新创建
    """
    if not os.path.exists(persist_dir):
        logger.info(f"向量数据库目录不存在: {persist_dir}")
        return True

    if force_recreate:
        logger.info("强制重新创建向量数据库")
        return True

    try:
        import shutil
        # 尝试删除现有向量数据库
        logger.warning(f"发现现有向量数据库: {persist_dir}")
        choice = input("是否删除现有向量数据库并重新创建？(y/N): ").lower().strip()

        if choice == 'y' or choice == 'yes':
            try:
                shutil.rmtree(persist_dir)
                logger.info(f"✅ 成功删除现有向量数据库")
                return True
            except Exception as e:
                logger.error(f"❌ 删除失败: {str(e)}")
                logger.info("尝试使用Windows方式强制删除...")

                # Windows系统强制删除
                try:
                    import stat
                    def remove_readonly(func, path, excinfo):
                        os.chmod(path, stat.S_IWRITE)
                        func(path)

                    shutil.rmtree(persist_dir, onerror=remove_readonly)
                    logger.info(f"✅ 强制删除成功")
                    return True
                except Exception as e2:
                    logger.error(f"❌ 强制删除也失败: {str(e2)}")
                    logger.info("将跳过创建步骤，仅加载现有数据库")
                    return False
        else:
            logger.info("选择保留现有向量数据库，跳过创建步骤")
            return False

    except Exception as e:
        logger.error(f"检查现有向量数据库时出错: {str(e)}")
        return True

def create_vector_database(force_recreate: bool = False, batch_size: int = 100):
    """
    创建向量数据库

    Args:
        force_recreate: 是否强制重新创建
        batch_size: 批处理大小
    """
    logger.info("=" * 80)
    logger.info("🚀 开始创建向量数据库...")
    logger.info("=" * 80)

    try:
        # 1️⃣ 加载配置
        logger.info("\n📋 Step 1: 加载配置...")
        config = Config()
        persist_dir = config.vectorstore.persist_directory
        logger.info(f"向量数据库路径: {persist_dir}")
        logger.info(f"文档路径: {config.documents.path}")

        # 2️⃣ 检查现有向量数据库
        logger.info("\n🔍 Step 2: 检查现有向量数据库...")
        should_create = check_existing_vectorstore(persist_dir, force_recreate)

        if not should_create:
            logger.info("✅ 向量数据库已存在，创建完成")
            return True

        # 3️⃣ 处理文档
        logger.info("\n📂 Step 3: 处理文档...")
        doc_processor = DocumentProcessor(config)

        start_time = time.time()
        documents = doc_processor.process_document()
        processing_time = time.time() - start_time

        logger.info(f"✅ 文档处理完成:")
        logger.info(f"   - 文档数量: {len(documents)}")
        logger.info(f"   - 处理耗时: {processing_time:.2f}秒")

        if len(documents) == 0:
            logger.error("❌ 没有找到任何文档，无法创建向量数据库")
            return False

        # 4️⃣ 创建嵌入模型
        logger.info("\n🔧 Step 4: 创建嵌入模型...")
        embedding_start = time.time()
        embedding = create_embeddings(config)
        embedding_time = time.time() - embedding_start
        logger.info(f"✅ 嵌入模型创建完成 (耗时: {embedding_time:.2f}秒)")

        # 5️⃣ 创建向量数据库管理器
        logger.info("\n💾 Step 5: 创建向量数据库...")
        vectorstore_start = time.time()

        vectorstore_manager = VectorStoreManager(config, embedding=embedding)

        # 计算批次数
        total_batches = (len(documents) + batch_size - 1) // batch_size
        logger.info(f"将分 {total_batches} 批次处理，每批次 {batch_size} 个文档")

        # 创建向量数据库
        vectorstore_manager.create_or_load_vectorstore(documents=documents)

        vectorstore_time = time.time() - vectorstore_start
        total_time = time.time() - start_time

        # 6️⃣ 验证创建结果
        logger.info("\n🔍 Step 6: 验证创建结果...")
        try:
            collection = vectorstore_manager.vectorstore._collection
            doc_count = collection.count()
            logger.info(f"✅ 向量数据库验证成功:")
            logger.info(f"   - 存储文档数: {doc_count}")
            logger.info(f"   - 集合名称: {config.vectorstore.collection_name}")
            logger.info(f"   - 存储路径: {persist_dir}")

            if doc_count > 0:
                logger.info("\n" + "=" * 80)
                logger.info("🎉 向量数据库创建成功！")
                logger.info("=" * 80)
                logger.info(f"📊 创建统计:")
                logger.info(f"   - 文档数量: {len(documents)}")
                logger.info(f"   - 文档处理耗时: {processing_time:.2f}秒")
                logger.info(f"   - 向量数据库创建耗时: {vectorstore_time:.2f}秒")
                logger.info(f"   - 总耗时: {total_time:.2f}秒")
                logger.info(f"   - 平均每文档耗时: {total_time/len(documents)*1000:.1f}毫秒")
                logger.info("=" * 80)
                return True
            else:
                logger.error("❌ 向量数据库创建失败：没有存储任何文档")
                return False

        except Exception as e:
            logger.error(f"❌ 验证向量数据库时出错: {str(e)}")
            return False

    except Exception as e:
        logger.error(f"❌ 创建向量数据库失败: {str(e)}", exc_info=True)
        return False

def create_vector_database_with_progress(batch_size: int = 50):
    """
    创建向量数据库（带进度显示）

    Args:
        batch_size: 批处理大小
    """
    logger.info("=" * 80)
    logger.info("🚀 开始创建向量数据库（带进度显示）...")
    logger.info("=" * 80)

    try:
        # 1️⃣ 加载配置
        config = Config()
        persist_dir = config.vectorstore.persist_directory

        # 检查现有向量数据库
        if not check_existing_vectorstore(persist_dir, force_recreate=False):
            logger.info("✅ 向量数据库已存在，创建完成")
            return True

        # 2️⃣ 处理文档
        logger.info("\n📂 Step 1: 处理文档...")
        doc_processor = DocumentProcessor(config)
        documents = doc_processor.process_document()

        logger.info(f"✅ 获取到 {len(documents)} 个文档")

        # 3️⃣ 创建嵌入模型和向量库管理器
        logger.info("\n🔧 Step 2: 准备模型...")
        embedding = create_embeddings(config)
        vectorstore_manager = VectorStoreManager(config, embedding=embedding)

        # 4️⃣ 分批创建向量数据库
        logger.info("\n💾 Step 3: 分批创建向量数据库...")

        from langchain.schema import Document
        from langchain_community.vectorstores import Chroma
        import tempfile
        import shutil

        # 创建临时目录
        temp_dir = tempfile.mkdtemp(prefix="chroma_temp_")
        logger.info(f"使用临时目录: {temp_dir}")

        try:
            total_batches = (len(documents) + batch_size - 1) // batch_size
            processed_docs = 0
            start_time = time.time()

            for batch_idx in range(total_batches):
                start_idx = batch_idx * batch_size
                end_idx = min(start_idx + batch_size, len(documents))
                batch_docs = documents[start_idx:end_idx]

                batch_start_time = time.time()

                # 如果是第一批，创建新的向量数据库
                if batch_idx == 0:
                    logger.info(f"创建第一批向量数据库 ({len(batch_docs)} 个文档)...")
                    vectorstore = Chroma.from_documents(
                        documents=batch_docs,
                        embedding=embedding,
                        persist_directory=temp_dir,
                        collection_name=config.vectorstore.collection_name
                    )
                else:
                    # 后续批次添加到现有数据库
                    logger.info(f"添加第 {batch_idx + 1}/{total_batches} 批文档 ({len(batch_docs)} 个文档)...")
                    vectorstore.add_documents(batch_docs)

                batch_time = time.time() - batch_start_time
                processed_docs += len(batch_docs)
                progress = (processed_docs / len(documents)) * 100

                # 显示进度
                logger.info(f"✅ 批次 {batch_idx + 1}/{total_batches} 完成 "
                           f"({progress:.1f}%, {len(batch_docs)}/batch, "
                           f"{batch_time:.1f}s)")

                # 每完成几个批次就持久化一次
                if (batch_idx + 1) % 3 == 0 or batch_idx == total_batches - 1:
                    logger.info("💾 持久化向量数据库...")
                    vectorstore.persist()

            # 5️⃣ 移动到最终位置
            logger.info(f"\n📁 移动向量数据库到最终位置: {persist_dir}")

            if os.path.exists(persist_dir):
                shutil.rmtree(persist_dir)
            shutil.move(temp_dir, persist_dir)

            total_time = time.time() - start_time

            # 6️⃣ 验证结果
            final_vectorstore = Chroma(
                persist_directory=persist_dir,
                embedding_function=embedding,
                collection_name=config.vectorstore.collection_name
            )

            doc_count = final_vectorstore._collection.count()

            logger.info("\n" + "=" * 80)
            logger.info("🎉 向量数据库创建成功！")
            logger.info("=" * 80)
            logger.info(f"📊 最终统计:")
            logger.info(f"   - 总文档数: {len(documents)}")
            logger.info(f"   - 存储文档数: {doc_count}")
            logger.info(f"   - 批次数量: {total_batches}")
            logger.info(f"   - 批次大小: {batch_size}")
            logger.info(f"   - 总耗时: {total_time:.2f}秒")
            logger.info(f"   - 平均速度: {len(documents)/total_time:.1f} 文档/秒")
            logger.info(f"   - 存储路径: {persist_dir}")
            logger.info("=" * 80)

            return True

        finally:
            # 清理临时目录
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

    except Exception as e:
        logger.error(f"❌ 创建向量数据库失败: {str(e)}", exc_info=True)
        return False

# ================================
# 命令行接口
# ================================

def main():
    """主函数"""
    global logger
    logger = setup_logging()

    print("=" * 80)
    print("🗃️  向量数据库创建工具")
    print("=" * 80)
    print("功能说明:")
    print("1. 创建RAG系统的向量数据库")
    print("2. 支持批量处理，显示进度")
    print("3. 自动处理文件锁定问题")
    print("4. 支持强制重新创建")
    print("=" * 80)

    try:
        # 解析命令行参数
        force_recreate = False
        batch_size = 50
        show_progress = False

        if len(sys.argv) > 1:
            for arg in sys.argv[1:]:
                if arg == "--force" or arg == "-f":
                    force_recreate = True
                elif arg == "--progress" or arg == "-p":
                    show_progress = True
                elif arg.startswith("--batch-size="):
                    try:
                        batch_size = int(arg.split("=")[1])
                    except:
                        logger.warning(f"无效的批处理大小: {arg}")
                elif arg == "--help" or arg == "-h":
                    print("\n使用方法:")
                    print("  python create_vectorstore.py [选项]")
                    print("\n选项:")
                    print("  -f, --force        强制重新创建向量数据库")
                    print("  -p, --progress     显示详细进度")
                    print("  --batch-size=N     设置批处理大小 (默认: 50)")
                    print("  -h, --help         显示帮助信息")
                    return

        # 显示配置信息
        logger.info(f"启动参数:")
        logger.info(f"  - 强制重新创建: {'是' if force_recreate else '否'}")
        logger.info(f"  - 显示进度: {'是' if show_progress else '否'}")
        logger.info(f"  - 批处理大小: {batch_size}")

        # 选择创建方式
        if show_progress:
            success = create_vector_database_with_progress(batch_size)
        else:
            success = create_vector_database(force_recreate, batch_size)

        if success:
            print(f"\n✅ 向量数据库创建成功！")
            print(f"📝 详细日志请查看: vectorstore_creation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
            print(f"\n🚀 现在可以启动 RAG 服务:")
            print(f"   python rag_fastapi.py")
        else:
            print(f"\n❌ 向量数据库创建失败！")
            print(f"📝 请查看日志文件了解详细错误信息")
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("\n⚠️ 用户中断操作")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ 程序执行出错: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()