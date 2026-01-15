"""
音轨提取核心逻辑
从视频中提取音轨或导出静音视频
"""

import os
import sys
import subprocess
from typing import List
from PyQt6.QtCore import QThread, pyqtSignal

def get_ffmpeg_path() -> str:
    """获取FFmpeg可执行文件路径"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    ffmpeg_path = os.path.join(base_path, 'resources', 'ffmpeg.exe')
    if os.path.exists(ffmpeg_path):
        return ffmpeg_path
    return 'ffmpeg'


# 支持的视频格式
SUPPORTED_VIDEO_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv', '.wmv', '.m4v'}

# 音频输出格式配置
AUDIO_OUTPUT_FORMATS = {
    'MP3': {'ext': '.mp3', 'codec': 'libmp3lame', 'args': ['-q:a', '2']},
    'AAC': {'ext': '.m4a', 'codec': 'aac', 'args': ['-b:a', '192k']},
    'WAV': {'ext': '.wav', 'codec': 'pcm_s16le', 'args': []},
    'FLAC': {'ext': '.flac', 'codec': 'flac', 'args': []},
    '保留原编码': {'ext': '', 'codec': 'copy', 'args': []},
}


class AudioExtractor(QThread):
    """音轨提取线程"""
    
    progress_updated = pyqtSignal(str, int, str)  # video_path, 进度, 状态
    video_completed = pyqtSignal(str, str)  # video_path, output_path
    video_failed = pyqtSignal(str, str)  # video_path, error
    all_completed = pyqtSignal(int, int)  # success_count, fail_count
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.videos: List[str] = []
        self.output_folder: str = ""
        self.output_format: str = "MP3"
        self.extract_audio: bool = True  # True=提取音轨, False=静音视频
        self._cancelled = False
    
    def setup(self, videos: List[str], output_folder: str, 
              output_format: str, extract_audio: bool = True):
        """配置提取参数"""
        self.videos = videos
        self.output_folder = output_folder
        self.output_format = output_format
        self.extract_audio = extract_audio
        self._cancelled = False
    
    def stop(self):
        self._cancelled = True
    
    def run(self):
        success, fail = 0, 0
        total = len(self.videos)
        
        for i, video_path in enumerate(self.videos):
            if self._cancelled:
                break
            
            try:
                self.progress_updated.emit(video_path, int((i / total) * 100), f"处理中 ({i+1}/{total})")
                output_path = self._process_video(video_path)
                self.video_completed.emit(video_path, output_path)
                success += 1
            except Exception as e:
                self.video_failed.emit(video_path, str(e))
                fail += 1
        
        self.all_completed.emit(success, fail)
    
    def _process_video(self, video_path: str) -> str:
        """处理单个视频"""
        basename = os.path.splitext(os.path.basename(video_path))[0]
        
        if self.extract_audio:
            # 提取音轨
            fmt = AUDIO_OUTPUT_FORMATS.get(self.output_format, AUDIO_OUTPUT_FORMATS['MP3'])
            ext = fmt['ext'] if fmt['ext'] else self._get_original_audio_ext(video_path)
            output_path = os.path.join(self.output_folder, f"{basename}{ext}")
            
            cmd = [get_ffmpeg_path(), '-y', '-i', video_path, '-vn']
            if fmt['codec'] != 'copy':
                cmd.extend(['-acodec', fmt['codec']])
                cmd.extend(fmt['args'])
            else:
                cmd.extend(['-acodec', 'copy'])
            cmd.append(output_path)
        else:
            # 静音视频
            ext = os.path.splitext(video_path)[1]
            output_path = os.path.join(self.output_folder, f"{basename}_muted{ext}")
            cmd = [get_ffmpeg_path(), '-y', '-i', video_path, '-an', '-c:v', 'copy', output_path]
        
        self._run_ffmpeg(cmd)
        return output_path
    
    def _get_original_audio_ext(self, video_path: str) -> str:
        """获取原始音频格式的扩展名"""
        try:
            cmd = [get_ffmpeg_path(), '-i', video_path, '-hide_banner']
            result = subprocess.run(cmd, capture_output=True, text=True, 
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            output = result.stderr
            if 'aac' in output.lower():
                return '.m4a'
            elif 'mp3' in output.lower():
                return '.mp3'
            elif 'opus' in output.lower():
                return '.opus'
            else:
                return '.aac'
        except:
            return '.aac'
    
    def _run_ffmpeg(self, cmd: List):
        """执行FFmpeg命令"""
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        _, stderr = process.communicate()
        
        if process.returncode != 0:
            raise Exception(f"FFmpeg 错误: {stderr.decode('utf-8', errors='ignore')[:200]}")


def scan_video_files(folder: str) -> List[str]:
    """扫描文件夹中的视频文件"""
    videos = []
    for root, _, files in os.walk(folder):
        for f in files:
            if os.path.splitext(f)[1].lower() in SUPPORTED_VIDEO_FORMATS:
                videos.append(os.path.join(root, f))
    return sorted(videos)
