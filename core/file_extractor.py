"""
文件提取核心逻辑
从嵌套文件夹中提取指定格式的文件
"""

import os
import shutil
from pathlib import Path
from typing import List, Dict
from PyQt6.QtCore import QThread, pyqtSignal


class FileExtractor(QThread):
    """文件提取线程"""
    
    # 信号定义
    progress_updated = pyqtSignal(int, str)  # 进度百分比, 状态文本
    extract_completed = pyqtSignal(int)       # 提取的文件数量
    extract_failed = pyqtSignal(str)          # 错误信息
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.source_folder: str = ""
        self.target_folder: str = ""
        self.file_extensions: List[str] = []  # 空列表表示提取全部
        self.extract_all: bool = False
        self._cancelled = False
    
    def setup(self, source_folder: str, target_folder: str, 
              file_extensions: List[str], extract_all: bool = False):
        """配置提取参数"""
        self.source_folder = source_folder
        self.target_folder = target_folder
        self.file_extensions = [ext.lower().strip('.') for ext in file_extensions]
        self.extract_all = extract_all
        self._cancelled = False
    
    def cancel(self):
        """取消提取"""
        self._cancelled = True
    
    def run(self):
        """执行文件提取"""
        try:
            if not os.path.isdir(self.source_folder):
                self.extract_failed.emit("源文件夹不存在")
                return
            
            # 创建目标文件夹
            os.makedirs(self.target_folder, exist_ok=True)
            
            self.progress_updated.emit(0, "扫描文件...")
            
            # 收集所有匹配的文件
            files_to_extract = []
            for root, dirs, files in os.walk(self.source_folder):
                if self._cancelled:
                    return
                    
                for filename in files:
                    if self._cancelled:
                        return
                    
                    filepath = os.path.join(root, filename)
                    
                    if self.extract_all:
                        # 提取全部文件
                        files_to_extract.append(filepath)
                    else:
                        # 检查扩展名
                        ext = os.path.splitext(filename)[1].lower().strip('.')
                        if ext in self.file_extensions:
                            files_to_extract.append(filepath)
            
            if self._cancelled:
                return
            
            if not files_to_extract:
                self.extract_completed.emit(0)
                return
            
            total_files = len(files_to_extract)
            self.progress_updated.emit(5, f"找到 {total_files} 个文件，开始提取...")
            
            # 提取文件
            extracted_count = 0
            name_counter = {}  # 用于处理重名文件
            
            for i, filepath in enumerate(files_to_extract):
                if self._cancelled:
                    return
                
                filename = os.path.basename(filepath)
                
                # 处理重名文件
                target_path = os.path.join(self.target_folder, filename)
                if os.path.exists(target_path):
                    name, ext = os.path.splitext(filename)
                    count = name_counter.get(filename, 1)
                    name_counter[filename] = count + 1
                    filename = f"{name}_{count}{ext}"
                    target_path = os.path.join(self.target_folder, filename)
                
                try:
                    shutil.copy2(filepath, target_path)
                    extracted_count += 1
                except Exception as e:
                    # 记录错误但继续处理其他文件
                    pass
                
                # 更新进度
                progress = 5 + int((i + 1) / total_files * 95)
                self.progress_updated.emit(progress, f"提取中: {i + 1}/{total_files}")
            
            if self._cancelled:
                return
            
            self.progress_updated.emit(100, f"完成! 已提取 {extracted_count} 个文件")
            self.extract_completed.emit(extracted_count)
            
        except Exception as e:
            self.extract_failed.emit(f"提取失败: {str(e)}")


def count_files_in_folder(folder_path: str, extensions: List[str] = None, 
                          extract_all: bool = False) -> Dict:
    """
    统计文件夹中的文件
    返回: {'total': int, 'matched': int, 'by_ext': {ext: count}}
    """
    result = {
        'total': 0,
        'matched': 0,
        'by_ext': {}
    }
    
    if not os.path.isdir(folder_path):
        return result
    
    extensions = [ext.lower().strip('.') for ext in (extensions or [])]
    
    for root, dirs, files in os.walk(folder_path):
        for filename in files:
            result['total'] += 1
            ext = os.path.splitext(filename)[1].lower().strip('.')
            
            # 统计各扩展名
            result['by_ext'][ext] = result['by_ext'].get(ext, 0) + 1
            
            # 统计匹配数量
            if extract_all or ext in extensions:
                result['matched'] += 1
    
    return result
