"""
视频转 GIF/WebP 核心逻辑
使用 FFmpeg 将视频片段转换为高质量动图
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

# 输出格式配置
GIF_OUTPUT_FORMATS = {
    'GIF': {'ext': '.gif', 'use_palette': True},
    'WebP': {'ext': '.webp', 'use_palette': False},
}


class GifConverter(QThread):
    """视频转 GIF 线程"""
    
    progress_updated = pyqtSignal(str, int, str)  # video_path, 进度, 状态
    video_completed = pyqtSignal(str, str)  # video_path, output_path
    video_failed = pyqtSignal(str, str)  # video_path, error
    all_completed = pyqtSignal(int, int)  # success_count, fail_count
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.videos: List[str] = []
        self.output_folder: str = ""
        self.output_format: str = "GIF"
        self.start_time: float = 0.0  # 起始时间 (秒)
        self.duration: float = 5.0    # 持续时间 (秒)
        self.fps: int = 15            # 帧率
        self.width: int = 480         # 宽度 (px), 高度等比缩放
        self.loop: int = 0            # 0=无限循环
        self._cancelled = False
    
    def setup(self, videos: List[str], output_folder: str, output_format: str,
              start_time: float, duration: float, fps: int, width: int, loop: int):
        """配置转换参数"""
        self.videos = videos
        self.output_folder = output_folder
        self.output_format = output_format
        self.start_time = start_time
        self.duration = duration
        self.fps = fps
        self.width = width
        self.loop = loop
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
                self.progress_updated.emit(video_path, int((i / total) * 100), f"转换中 ({i+1}/{total})")
                output_path = self._convert_video(video_path)
                self.video_completed.emit(video_path, output_path)
                success += 1
            except Exception as e:
                self.video_failed.emit(video_path, str(e))
                fail += 1
        
        self.all_completed.emit(success, fail)
    
    def _convert_video(self, video_path: str) -> str:
        """转换单个视频"""
        basename = os.path.splitext(os.path.basename(video_path))[0]
        fmt = GIF_OUTPUT_FORMATS.get(self.output_format, GIF_OUTPUT_FORMATS['GIF'])
        output_path = os.path.join(self.output_folder, f"{basename}{fmt['ext']}")
        
        if self.output_format == 'GIF':
            # GIF 使用调色板优化画质
            self._run_gif_with_palette(video_path, output_path)
        else:
            # WebP 直接转换
            self._run_webp_convert(video_path, output_path)
        
        return output_path
    
    def _run_gif_with_palette(self, input_path: str, output_path: str):
        """使用调色板生成高质量 GIF"""
        # 构建滤镜
        vf = f"fps={self.fps},scale={self.width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse"
        
        cmd = [
            get_ffmpeg_path(), '-y',
            '-ss', str(self.start_time),
            '-t', str(self.duration),
            '-i', input_path,
            '-vf', vf,
            '-loop', str(self.loop),
            output_path
        ]
        self._run_ffmpeg(cmd)
    
    def _run_webp_convert(self, input_path: str, output_path: str):
        """生成 WebP 动图"""
        vf = f"fps={self.fps},scale={self.width}:-1:flags=lanczos"
        
        cmd = [
            get_ffmpeg_path(), '-y',
            '-ss', str(self.start_time),
            '-t', str(self.duration),
            '-i', input_path,
            '-vf', vf,
            '-loop', str(self.loop),
            '-quality', '80',
            output_path
        ]
        self._run_ffmpeg(cmd)
    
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


def get_video_duration(video_path: str) -> float:
    """获取视频时长 (秒)"""
    try:
        cmd = [
            get_ffmpeg_path(), '-i', video_path, '-hide_banner'
        ]
        result = subprocess.run(cmd, capture_output=True, text=True,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        # 从 stderr 解析 Duration
        import re
        match = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', result.stderr)
        if match:
            h, m, s = match.groups()
            return int(h) * 3600 + int(m) * 60 + float(s)
    except:
        pass
    return 0.0


def scan_video_files(folder: str) -> List[str]:
    """扫描文件夹中的视频文件"""
    videos = []
    for root, _, files in os.walk(folder):
        for f in files:
            if os.path.splitext(f)[1].lower() in SUPPORTED_VIDEO_FORMATS:
                videos.append(os.path.join(root, f))
    return sorted(videos)
