"""
全能压缩核心逻辑
支持图片、视频、GIF 的智能压缩
"""

import os
import sys
import subprocess
import shutil
from dataclasses import dataclass
from typing import Optional, List, Tuple
from PyQt6.QtCore import QThread, pyqtSignal

# 尝试导入 Pillow
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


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


def _parse_ffmpeg_error(stderr: bytes) -> str:
    """从stderr中提取有用的错误信息"""
    text = stderr.decode('utf-8', errors='ignore')
    lines = text.strip().split('\n')
    
    # 查找包含 error 的行
    error_lines = [l.strip() for l in lines if 'error' in l.lower() or 'invalid' in l.lower()]
    if error_lines:
        return error_lines[-1][:150]
    
    # 如果没有明确错误，返回最后几行
    if len(lines) >= 3:
        return ' | '.join(lines[-3:])[:150]
    return text[-200:] if len(text) > 200 else text


# 支持的格式
IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}
VIDEO_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv'}
GIF_FORMATS = {'.gif'}
AUDIO_FORMATS = {'.wav', '.mp3', '.flac', '.aac', '.m4a', '.ogg', '.wma'}

ALL_FORMATS = IMAGE_FORMATS | VIDEO_FORMATS | GIF_FORMATS | AUDIO_FORMATS


@dataclass
class CompressionConfig:
    """压缩配置"""
    # 图片设置
    image_quality: int = 80  # 1-100
    image_max_width: int = 1920
    image_output_format: str = "保持原格式"  # 保持原格式/WebP/JPG
    
    # 视频设置
    video_crf: int = 28
    video_resolution: str = "保持原始"  # 保持原始/1080P/720P/480P
    
    # GIF 设置
    gif_fps: int = 10
    gif_max_width: int = 480
    gif_colors: int = 128
    gif_to_webp: bool = False
    
    # 音频设置
    audio_bitrate: int = 128  # kbps
    audio_output_format: str = "MP3"  # MP3/AAC/保持原格式
    
    # 输出设置
    output_folder: str = ""
    add_suffix: bool = True


@dataclass
class FileInfo:
    """文件信息"""
    path: str
    name: str
    size: int
    file_type: str  # image/video/gif
    estimated_size: int = 0


def scan_files(folder: str, recursive: bool = True) -> List[FileInfo]:
    """扫描文件夹中的媒体文件"""
    files = []
    
    if recursive:
        for root, _, filenames in os.walk(folder):
            for f in filenames:
                # 跳过已处理的文件
                base_name = os.path.splitext(f)[0].lower()
                if '_processed' in base_name or '_compressed' in base_name:
                    continue
                ext = os.path.splitext(f)[1].lower()
                if ext in ALL_FORMATS:
                    path = os.path.join(root, f)
                    file_type = get_file_type(ext)
                    files.append(FileInfo(
                        path=path,
                        name=f,
                        size=os.path.getsize(path),
                        file_type=file_type
                    ))
    else:
        for f in os.listdir(folder):
            path = os.path.join(folder, f)
            if os.path.isfile(path):
                # 跳过已处理的文件
                base_name = os.path.splitext(f)[0].lower()
                if '_processed' in base_name or '_compressed' in base_name:
                    continue
                ext = os.path.splitext(f)[1].lower()
                if ext in ALL_FORMATS:
                    file_type = get_file_type(ext)
                    files.append(FileInfo(
                        path=path,
                        name=f,
                        size=os.path.getsize(path),
                        file_type=file_type
                    ))
    
    print(f"[DEBUG] scan_files: folder={folder}, recursive={recursive}, found={len(files)} files")
    return sorted(files, key=lambda x: x.name)


def get_file_type(ext: str) -> str:
    """根据扩展名判断文件类型"""
    if ext in IMAGE_FORMATS:
        return 'image'
    elif ext in VIDEO_FORMATS:
        return 'video'
    elif ext in GIF_FORMATS:
        return 'gif'
    elif ext in AUDIO_FORMATS:
        return 'audio'
    return 'unknown'


def estimate_compressed_size(file_info: FileInfo, config: CompressionConfig) -> int:
    """预估压缩后大小"""
    original_size = file_info.size
    
    if file_info.file_type == 'image':
        # 图片: 根据质量粗略估算
        ratio = config.image_quality / 100.0 * 0.5 + 0.2  # 20%-70%
        return int(original_size * ratio)
    
    elif file_info.file_type == 'video':
        # 视频: 根据 CRF 估算
        if config.video_crf <= 18:
            ratio = 0.8
        elif config.video_crf <= 23:
            ratio = 0.5
        elif config.video_crf <= 28:
            ratio = 0.3
        else:
            ratio = 0.2
        return int(original_size * ratio)
    
    elif file_info.file_type == 'gif':
        # GIF: 根据帧率和颜色估算
        ratio = (config.gif_fps / 15.0) * (config.gif_colors / 256.0) * 0.5
        return int(original_size * ratio)
    
    elif file_info.file_type == 'audio':
        # 音频: 根据比特率估算 (WAV转MP3压缩率约 1:10)
        if config.audio_bitrate <= 128:
            ratio = 0.1
        elif config.audio_bitrate <= 192:
            ratio = 0.15
        else:
            ratio = 0.2
        return int(original_size * ratio)
    
    return original_size


def format_size(size_bytes: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


class UniversalCompressor(QThread):
    """通用压缩线程"""
    
    progress_updated = pyqtSignal(str, int, str)  # path, progress, msg
    file_completed = pyqtSignal(str, str, int, int)  # path, output_path, old_size, new_size
    file_failed = pyqtSignal(str, str)  # path, error
    all_completed = pyqtSignal(int, int, int, int)  # success, fail, saved_bytes, total_original
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.files: List[FileInfo] = []
        self.config = CompressionConfig()
        self._cancelled = False
    
    def setup(self, files: List[FileInfo], config: CompressionConfig):
        self.files = files
        self.config = config
        self._cancelled = False
    
    def stop(self):
        self._cancelled = True
    
    def run(self):
        success, fail = 0, 0
        total_original, total_new = 0, 0
        
        for i, file_info in enumerate(self.files):
            if self._cancelled:
                break
            
            try:
                self.progress_updated.emit(
                    file_info.path, 
                    int((i / len(self.files)) * 100),
                    f"处理中 ({i+1}/{len(self.files)})"
                )
                
                output_path, new_size = self._compress_file(file_info)
                
                total_original += file_info.size
                total_new += new_size
                
                self.file_completed.emit(file_info.path, output_path, file_info.size, new_size)
                success += 1
                
            except Exception as e:
                self.file_failed.emit(file_info.path, str(e))
                fail += 1
        
        saved = total_original - total_new
        self.all_completed.emit(success, fail, saved, total_original)
    
    def _compress_file(self, file_info: FileInfo) -> Tuple[str, int]:
        """压缩单个文件"""
        if file_info.file_type == 'image':
            return self._compress_image(file_info)
        elif file_info.file_type == 'video':
            return self._compress_video(file_info)
        elif file_info.file_type == 'gif':
            return self._compress_gif(file_info)
        elif file_info.file_type == 'audio':
            return self._compress_audio(file_info)
        else:
            raise Exception(f"不支持的文件类型: {file_info.file_type}")
    
    def _get_output_path(self, file_info: FileInfo, new_ext: str = None) -> str:
        """生成输出路径"""
        base_name = os.path.splitext(file_info.name)[0]
        ext = new_ext or os.path.splitext(file_info.name)[1]
        
        if self.config.add_suffix:
            output_name = f"{base_name}_compressed{ext}"
        else:
            output_name = f"{base_name}{ext}"
        
        return os.path.join(self.config.output_folder, output_name)
    
    def _compress_image(self, file_info: FileInfo) -> Tuple[str, int]:
        """压缩图片"""
        if not PIL_AVAILABLE:
            raise Exception("需要安装 Pillow: pip install Pillow")
        
        img = Image.open(file_info.path)
        
        # 转换模式
        if img.mode in ('RGBA', 'P'):
            if self.config.image_output_format == 'JPG':
                img = img.convert('RGB')
        
        # 缩放
        if self.config.image_max_width > 0 and img.width > self.config.image_max_width:
            ratio = self.config.image_max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((self.config.image_max_width, new_height), Image.Resampling.LANCZOS)
        
        # 确定输出格式和路径
        if self.config.image_output_format == 'WebP':
            output_path = self._get_output_path(file_info, '.webp')
            img.save(output_path, 'WEBP', quality=self.config.image_quality)
        elif self.config.image_output_format == 'JPG':
            output_path = self._get_output_path(file_info, '.jpg')
            img.save(output_path, 'JPEG', quality=self.config.image_quality)
        else:
            # 保持原格式
            ext = os.path.splitext(file_info.name)[1].lower()
            output_path = self._get_output_path(file_info)
            if ext in ['.jpg', '.jpeg']:
                img.save(output_path, 'JPEG', quality=self.config.image_quality)
            elif ext == '.png':
                img.save(output_path, 'PNG', optimize=True)
            elif ext == '.webp':
                img.save(output_path, 'WEBP', quality=self.config.image_quality)
            else:
                img.save(output_path)
        
        return output_path, os.path.getsize(output_path)
    
    def _compress_video(self, file_info: FileInfo) -> Tuple[str, int]:
        """压缩视频"""
        output_path = self._get_output_path(file_info, '.mp4')
        ffmpeg = get_ffmpeg_path()
        
        cmd = [ffmpeg, '-y', '-i', file_info.path]
        
        # 分辨率
        res_map = {
            '1080P': '1920:1080',
            '720P': '1280:720',
            '480P': '854:480',
        }
        if self.config.video_resolution in res_map:
            cmd.extend(['-vf', f"scale={res_map[self.config.video_resolution]}:force_original_aspect_ratio=decrease"])
        
        cmd.extend(['-c:v', 'libx264', '-crf', str(self.config.video_crf)])
        cmd.extend(['-preset', 'medium'])
        cmd.extend(['-c:a', 'copy'])
        cmd.append(output_path)
        
        result = subprocess.run(cmd, capture_output=True,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        
        if result.returncode != 0:
            err_msg = _parse_ffmpeg_error(result.stderr)
            raise Exception(f"FFmpeg: {err_msg}")
        
        return output_path, os.path.getsize(output_path)
    
    def _compress_gif(self, file_info: FileInfo) -> Tuple[str, int]:
        """压缩 GIF"""
        ffmpeg = get_ffmpeg_path()
        
        if self.config.gif_to_webp:
            output_path = self._get_output_path(file_info, '.webp')
            cmd = [
                ffmpeg, '-y', '-i', file_info.path,
                '-vf', f"fps={self.config.gif_fps},scale={self.config.gif_max_width}:-1:flags=lanczos",
                '-loop', '0',
                '-quality', '80',
                output_path
            ]
        else:
            output_path = self._get_output_path(file_info, '.gif')
            # 使用调色板优化
            vf = f"fps={self.config.gif_fps},scale={self.config.gif_max_width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors={self.config.gif_colors}[p];[s1][p]paletteuse"
            cmd = [
                ffmpeg, '-y', '-i', file_info.path,
                '-vf', vf,
                output_path
            ]
        
        result = subprocess.run(cmd, capture_output=True,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        
        if result.returncode != 0:
            err_msg = _parse_ffmpeg_error(result.stderr)
            raise Exception(f"FFmpeg: {err_msg}")
        
        return output_path, os.path.getsize(output_path)
    
    def _compress_audio(self, file_info: FileInfo) -> Tuple[str, int]:
        """压缩音频"""
        ffmpeg = get_ffmpeg_path()
        
        # 确定输出格式
        if self.config.audio_output_format == 'MP3':
            output_path = self._get_output_path(file_info, '.mp3')
            codec = 'libmp3lame'
        elif self.config.audio_output_format == 'AAC':
            output_path = self._get_output_path(file_info, '.m4a')
            codec = 'aac'
        else:
            # 保持原格式
            ext = os.path.splitext(file_info.name)[1].lower()
            output_path = self._get_output_path(file_info)
            codec = 'copy' if ext == '.mp3' else 'libmp3lame'
        
        cmd = [
            ffmpeg, '-y', '-i', file_info.path,
            '-c:a', codec,
            '-b:a', f"{self.config.audio_bitrate}k",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        
        if result.returncode != 0:
            err_msg = _parse_ffmpeg_error(result.stderr)
            raise Exception(f"FFmpeg: {err_msg}")
        
        return output_path, os.path.getsize(output_path)
