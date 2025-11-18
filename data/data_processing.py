import json
from concurrent.futures import ProcessPoolExecutor, as_completed
import os

def process_file_segment(input_file, start_line, end_line, keyword, segment_id):
    """
    处理文件的一个段落
    
    参数:
        input_file: 输入文件路径
        start_line: 起始行号
        end_line: 结束行号
        keyword: 搜索关键词
        segment_id: 段落ID
    """
    extracted_texts = []
    matched_count = 0
    
    with open(input_file, 'r', encoding='utf-8') as f:
        for current_line, line in enumerate(f, 1):
            if current_line < start_line:
                continue
            if current_line > end_line:
                break
            
            try:
                data = json.loads(line.strip())
                text = data.get('text', '')
                
                if keyword in text:
                    extracted_texts.append(text)
                    matched_count += 1
                    
            except json.JSONDecodeError:
                continue
    
    print(f"段落 {segment_id} (行 {start_line}-{end_line}) 处理完成，匹配 {matched_count} 条")
    return extracted_texts

def count_lines(file_path):
    """快速计算文件行数"""
    print("正在计算文件总行数...")
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for count, _ in enumerate(f, 1):
            if count % 100000 == 0:
                print(f"已计数 {count} 行...")
    print(f"文件总行数: {count}")
    return count

def process_jsonl_file_multiprocess(input_file, output_file, keyword='成都', num_processes=None):
    """
    使用多进程处理JSONL文件
    
    参数:
        input_file: 输入的JSONL文件路径
        output_file: 输出的文本文件路径
        keyword: 要搜索的关键词
        num_processes: 进程数量，默认为CPU核心数
    """
    if num_processes is None:
        num_processes = os.cpu_count() or 4
    
    print(f"开始多进程处理文件: {input_file}")
    print(f"进程数: {num_processes}")
    print(f"搜索关键词: {keyword}")
    
    try:
        # 计算文件总行数
        total_lines = count_lines(input_file)
        
        # 计算每个进程处理的行数
        lines_per_process = total_lines // num_processes
        
        all_extracted_texts = []
        
        # 创建进程池
        with ProcessPoolExecutor(max_workers=num_processes) as executor:
            futures = []
            
            for i in range(num_processes):
                start_line = i * lines_per_process + 1
                end_line = (i + 1) * lines_per_process if i < num_processes - 1 else total_lines
                
                future = executor.submit(
                    process_file_segment,
                    input_file,
                    start_line,
                    end_line,
                    keyword,
                    i + 1
                )
                futures.append(future)
                print(f"进程 {i+1} 负责处理行 {start_line} 到 {end_line}")
            
            # 收集所有结果
            print(f"\n等待所有进程完成...")
            for future in as_completed(futures):
                result = future.result()
                all_extracted_texts.extend(result)
        
        # 保存结果
        print(f"\n保存结果到文件...")
        with open(output_file, 'w', encoding='utf-8') as f:
            for i, text in enumerate(all_extracted_texts, 1):
                f.write(text + '\n')
                if i < len(all_extracted_texts):
                    f.write('\n' + '='*50 + '\n\n')
        
        print(f"\n处理完成!")
        print(f"总行数: {total_lines}")
        print(f"匹配行数: {len(all_extracted_texts)}")
        print(f"结果已保存到: {output_file}")
        
    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
    except Exception as e:
        print(f"处理过程中出错: {e}")
        raise

if __name__ == '__main__':
    # 配置文件路径
    input_jsonl = r'D:\my_open_source_project\Intelligent Tourism Q&A System\data\rank_957.jsonl'
    output_txt = r'D:\my_open_source_project\Intelligent Tourism Q&A System\data\chengdu_texts.txt'
    
    # 多进程处理
    process_jsonl_file_multiprocess(input_jsonl, output_txt, keyword='成都')