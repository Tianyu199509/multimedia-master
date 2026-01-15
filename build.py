import os
import subprocess
import shutil
import sys

def build():
    # 打包参数
    params = [
        'pyinstaller',
        '--onefile',            # 打包成单个文件
        '--noconsole',          # 运行时不显示控制台窗口
        '--name=多功能媒体工具', # 生成的可执行文件名
        '--add-data=resources;resources', # 包含整个资源目录
        '--icon=logo.ico',      # 设置 EXE 图标
        '--clean',              # 打包前清理临时文件
        'main.py'               # 入口文件
    ]

    print(f"开始打包: {' '.join(params)}")
    
    try:
        # 执行打包指令
        subprocess.run(params, check=True)
        print("\n" + "="*50)
        print("打包成功！")
        print(f"可执行文件位于: {os.path.abspath('dist/多功能媒体工具.exe')}")
        print("="*50)
    except subprocess.CalledProcessError as e:
        print(f"打包失败: {e}")
    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == '__main__':
    # 确保环境中有 pyinstaller
    try:
        import PyInstaller
    except ImportError:
        print("正在尝试安装 PyInstaller...")
        # 尝试不同镜像源，针对部分环境下的 SSL Error (ValueError: check_hostname requires server_hostname)
        mirrors = [
            ["python", "-m", "pip", "install", "pyinstaller", "-i", "https://mirrors.aliyun.com/pypi/simple/", "--trusted-host", "mirrors.aliyun.com"],
            ["python", "-m", "pip", "install", "pyinstaller", "-i", "https://pypi.tuna.tsinghua.edu.cn/simple", "--trusted-host", "pypi.tuna.tsinghua.edu.cn"],
            ["python", "-m", "pip", "install", "pyinstaller", "-i", "http://pypi.douban.com/simple/", "--trusted-host", "pypi.douban.com"],
            ["python", "-m", "pip", "install", "pyinstaller", "-i", "http://mirrors.ustc.edu.cn/pypi/web/simple/", "--trusted-host", "mirrors.ustc.edu.cn"]
        ]
        
        success = False
        for cmd in mirrors:
            try:
                print(f"运行指令: {' '.join(cmd)}")
                subprocess.run(cmd, check=True)
                success = True
                break
            except Exception as e:
                print(f"该镜像安装失败: {e}")
        
        if not success:
            print("\n" + "!"*50)
            print("自动安装 PyInstaller 失败。请手动在控制台运行以下命令：")
            print("pip install pyinstaller -i http://pypi.douban.com/simple/ --trusted-host pypi.douban.com")
            print("!"*50 + "\n")
            sys.exit(1)
    
    build()
