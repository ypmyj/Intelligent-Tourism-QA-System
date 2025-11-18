import os
import glob

def fix_csv_for_excel(csv_file):
    """
    修复CSV文件，使Excel能正确显示中文
    添加UTF-8 BOM标记
    
    参数:
        csv_file: CSV文件路径
    """
    try:
        # 检查文件是否存在
        if not os.path.exists(csv_file):
            print(f"❌ 文件不存在: {csv_file}")
            return False
        
        # 创建备份（只备份一次）
        backup_file = csv_file + '.backup'
        if not os.path.exists(backup_file):
            with open(csv_file, 'r', encoding='utf-8') as f:
                content = f.read()
            with open(backup_file, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"📦 已创建备份: {backup_file}")
        else:
            print(f"ℹ️  备份已存在，跳过备份步骤")
        
        # 读取原文件内容（UTF-8编码）
        with open(csv_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 写入UTF-8-BOM格式（Excel能识别）
        with open(csv_file, 'w', encoding='utf-8-sig') as f:
            f.write(content)
        
        print(f"✅ 已修复 {csv_file}，现在可以在Excel中正常打开了！")
        return True
        
    except UnicodeDecodeError:
        print(f"❌ 文件编码错误，可能不是UTF-8编码: {csv_file}")
        return False
    except Exception as e:
        print(f"❌ 处理文件时出错: {e}")
        return False

def fix_all_csv_files(directory='.'):
    """
    批量修复目录下所有CSV文件
    
    参数:
        directory: 目录路径，默认为当前目录
    """
    # 查找所有CSV文件（排除备份文件）
    csv_files = glob.glob(os.path.join(directory, '*.csv'))
    
    if not csv_files:
        print("📭 当前目录没有找到CSV文件")
        return
    
    print(f"🔍 找到 {len(csv_files)} 个CSV文件\n")
    
    success_count = 0
    for csv_file in csv_files:
        print(f"\n处理文件: {os.path.basename(csv_file)}")
        print("-" * 50)
        if fix_csv_for_excel(csv_file):
            success_count += 1
    
    print("\n" + "=" * 50)
    print(f"📊 处理完成: {success_count}/{len(csv_files)} 个文件修复成功")
    print("=" * 50)

def restore_from_backup(csv_file):
    """
    从备份恢复文件
    
    参数:
        csv_file: 要恢复的CSV文件路径
    """
    backup_file = csv_file + '.backup'
    
    if not os.path.exists(backup_file):
        print(f"❌ 备份文件不存在: {backup_file}")
        return False
    
    try:
        with open(backup_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        with open(csv_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✅ 已从备份恢复: {csv_file}")
        return True
        
    except Exception as e:
        print(f"❌ 恢复失败: {e}")
        return False

if __name__ == '__main__':
    import sys
    
    print("=" * 50)
    print("CSV文件编码修复工具 - 解决Excel中文乱码问题")
    print("=" * 50)
    
    # 支持命令行参数
    if len(sys.argv) > 1:
        target_path = sys.argv[1]
        if os.path.isdir(target_path):
            print(f"\n📂 批量处理目录: {target_path}\n")
            fix_all_csv_files(target_path)
        elif os.path.isfile(target_path):
            print(f"\n📄 处理单个文件: {target_path}\n")
            fix_csv_for_excel(target_path)
        else:
            print(f"❌ 路径不存在: {target_path}")
    else:
        # 交互式菜单
        print("\n选择操作：")
        print("1. 修复单个文件")
        print("2. 批量修复当前目录所有CSV文件")
        print("3. 批量修复指定文件夹所有CSV文件")
        print("4. 从备份恢复文件")
        print("5. 直接修复成都.csv和毕节.csv")
        
        choice = input("\n请输入选项 (1/2/3/4/5): ").strip()
        
        if choice == '1':
            filename = input("请输入CSV文件完整路径: ").strip()
            # 去除可能的引号
            filename = filename.strip('"').strip("'")
            fix_csv_for_excel(filename)
            
        elif choice == '2':
            print("\n📂 当前目录:", os.getcwd())
            fix_all_csv_files('.')
            
        elif choice == '3':
            folder = input("请输入文件夹路径: ").strip()
            # 去除可能的引号
            folder = folder.strip('"').strip("'")
            if os.path.isdir(folder):
                fix_all_csv_files(folder)
            else:
                print(f"❌ 文件夹不存在: {folder}")
            
        elif choice == '4':
            filename = input("请输入要恢复的CSV文件完整路径: ").strip()
            # 去除可能的引号
            filename = filename.strip('"').strip("'")
            restore_from_backup(filename)
            
        elif choice == '5':
            print("\n开始修复已知的CSV文件...\n")
            files_to_fix = [r'D:\my_open_source_project\Intelligent Tourism Q&A System\data\成都.csv', 
                           r'D:\my_open_source_project\Intelligent Tourism Q&A System\data\毕节.csv']
            for file in files_to_fix:
                if os.path.exists(file):
                    print(f"\n处理文件: {file}")
                    print("-" * 50)
                    fix_csv_for_excel(file)
                else:
                    print(f"⚠️  文件不存在: {file}")
        else:
            print("❌ 无效的选项")
    
    print("\n按Enter键退出...")
    input()

