"""
音频合并核心逻辑
使用FFmpeg将多个音频文件合并为一个
支持GPU硬件加速和多线程优化
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict
from PyQt6.QtCore import QThread, pyqtSignal

from core.gpu_utils import detect_gpu, get_ffmpeg_hw_args, get_gpu_status_text


def get_ffmpeg_path() -> str:
    """获取FFmpeg可执行文件路径"""
    # 优先使用内嵌的FFmpeg
    if getattr(sys, 'frozen', False):
        # PyInstaller打包后的路径
        base_path = sys._MEIPASS
    else:
        # 开发环境路径
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    ffmpeg_path = os.path.join(base_path, 'resources', 'ffmpeg.exe')
    
    if os.path.exists(ffmpeg_path):
        return ffmpeg_path
    
    # 回退到系统PATH中的FFmpeg
    return 'ffmpeg'


# 支持的音频格式
SUPPORTED_AUDIO_FORMATS = {
    '.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac', '.wma', '.opus', '.aiff'
}

# 输出格式配置
OUTPUT_FORMATS = {
    'MP3': {
        'extension': '.mp3',
        'codec': 'libmp3lame',
        'qualities': {
            '320 kbps (最高质量)': ['-b:a', '320k'],
            '256 kbps (高质量)': ['-b:a', '256k'],
            '192 kbps (标准)': ['-b:a', '192k'],
            '128 kbps (较小体积)': ['-b:a', '128k'],
        }
    },
    'WAV': {
        'extension': '.wav',
        'codec': 'pcm_s16le',
        'qualities': {
            '16-bit PCM': ['-acodec', 'pcm_s16le'],
            '24-bit PCM': ['-acodec', 'pcm_s24le'],
            '32-bit Float': ['-acodec', 'pcm_f32le'],
        }
    },
    'FLAC': {
        'extension': '.flac',
        'codec': 'flac',
        'qualities': {
            '压缩级别 8 (最小体积)': ['-compression_level', '8'],
            '压缩级别 5 (平衡)': ['-compression_level', '5'],
            '压缩级别 0 (最快)': ['-compression_level', '0'],
        }
    }
}


class AudioMerger(QThread):
    """音频合并线程"""
    
    # 信号定义
    progress_updated = pyqtSignal(int, str)  # 进度百分比, 状态文本
    merge_completed = pyqtSignal(str)         # 输出文件路径
    merge_failed = pyqtSignal(str)            # 错误信息
    gpu_detected = pyqtSignal(str)            # GPU检测结果
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.audio_files: List[str] = []
        self.output_path: str = ""
        self.output_format: str = "MP3"
        self.quality_option: str = ""
        self._cancelled = False
        self.gpu_info: Dict = {}
    
    def setup(self, audio_files: List[str], output_path: str, 
              output_format: str, quality_option: str):
        """配置合并参数"""
        self.audio_files = audio_files
        self.output_path = output_path
        self.output_format = output_format
        self.quality_option = quality_option
        self._cancelled = False
    
    def cancel(self):
        """取消合并"""
        self._cancelled = True
    
    def run(self):
        """执行合并"""
        try:
            if not self.audio_files:
                self.merge_failed.emit("没有找到音频文件")
                return
            
            # 检测GPU
            self.progress_updated.emit(0, "检测硬件...")
            self.gpu_info = detect_gpu()
            gpu_status = get_gpu_status_text(self.gpu_info)
            self.gpu_detected.emit(gpu_status)
            
            self.progress_updated.emit(5, "准备合并...")
            
            # 创建临时文件列表
            temp_dir = tempfile.mkdtemp()
            list_file = os.path.join(temp_dir, "filelist.txt")
            
            try:
                # 写入文件列表 (FFmpeg concat格式)
                with open(list_file, 'w', encoding='utf-8') as f:
                    for audio_file in self.audio_files:
                        # 转义单引号
                        escaped_path = audio_file.replace("'", "'\\''")
                        f.write(f"file '{escaped_path}'\n")
                
                if self._cancelled:
                    return
                
                self.progress_updated.emit(10, "转换音频格式...")
                
                # 获取输出配置
                format_config = OUTPUT_FORMATS[self.output_format]
                quality_args = format_config['qualities'].get(
                    self.quality_option, 
                    list(format_config['qualities'].values())[0]
                )
                
                # 确保输出文件有正确的扩展名
                output_ext = format_config['extension']
                if not self.output_path.lower().endswith(output_ext):
                    self.output_path = os.path.splitext(self.output_path)[0] + output_ext
                
                # 获取硬件加速参数
                hw_args = get_ffmpeg_hw_args(self.gpu_info)
                
                # 构建FFmpeg命令
                ffmpeg = get_ffmpeg_path()
                cmd = [
                    ffmpeg,
                    '-y',  # 覆盖输出文件
                    *hw_args,  # 多线程和硬件加速参数
                    '-f', 'concat',
                    '-safe', '0',
                    '-i', list_file,
                    '-c:a', format_config['codec'],
                    *quality_args,
                    self.output_path
                ]
                
                self.progress_updated.emit(20, "正在合并音频...")
                
                # 执行FFmpeg
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )
                
                # 等待完成（简化版，不解析进度）
                # 实际进度可以通过解析stderr获取，但对于合并操作，通常很快完成
                total_files = len(self.audio_files)
                for i in range(total_files):
                    if self._cancelled:
                        process.terminate()
                        return
                    # 模拟进度更新
                    progress = 20 + int((i + 1) / total_files * 70)
                    self.progress_updated.emit(progress, f"处理中: {i + 1}/{total_files}")
                    self.msleep(100)  # 短暂延迟以显示进度
                
                stdout, stderr = process.communicate()
                
                if self._cancelled:
                    return
                
                if process.returncode != 0:
                    error_msg = stderr.decode('utf-8', errors='ignore')
                    self.merge_failed.emit(f"FFmpeg错误: {error_msg[:500]}")
                    return
                
                self.progress_updated.emit(100, "合并完成!")
                self.merge_completed.emit(self.output_path)
                
            finally:
                # 清理临时文件
                try:
                    shutil.rmtree(temp_dir)
                except:
                    pass
                    
        except Exception as e:
            self.merge_failed.emit(f"合并失败: {str(e)}")


def scan_audio_files(folder_path: str) -> List[Dict]:
    """
    扫描文件夹中的音频文件
    返回: [{'path': str, 'name': str, 'format': str, 'size': int}, ...]
    """
    audio_files = []
    
    if not os.path.isdir(folder_path):
        return audio_files
    
    # 使用 os.walk 进行递归扫描
    for root, dirs, files in os.walk(folder_path):
        for filename in files:
            filepath = os.path.join(root, filename)
            
            ext = os.path.splitext(filename)[1].lower()
            if ext in SUPPORTED_AUDIO_FORMATS:
                audio_files.append({
                    'path': filepath,
                    'name': filename, # 保持只显示文件名，或者可以改为 os.path.relpath(filepath, folder_path) 显示相对路径
                    'format': ext[1:].upper(),
                    'size': os.path.getsize(filepath)
                })
    
    # 按从文件夹结构和文件名排序
    audio_files.sort(key=lambda x: x['path'])
    
    return audio_files


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
