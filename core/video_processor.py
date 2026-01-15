"""
视频批处理核心逻辑
支持压缩、分辨率调整、裁剪、循环、静音、封面提取
GPU加速（NVENC）和并行处理
"""

import os
import sys
import re
import subprocess
import tempfile
import shutil
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from PyQt6.QtCore import QThread, pyqtSignal, QObject

from core.gpu_utils import detect_gpu, get_gpu_status_text
from core.audio_merger import get_ffmpeg_path


# 支持的视频格式
SUPPORTED_VIDEO_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv', '.wmv'}

# 输出格式配置
VIDEO_OUTPUT_FORMATS = {
    'MP4': {'extension': '.mp4', 'codec_gpu': 'h264_nvenc', 'codec_cpu': 'libx264'},
    'WEBM': {'extension': '.webm', 'codec_gpu': 'libvpx-vp9', 'codec_cpu': 'libvpx-vp9'},
    'MOV': {'extension': '.mov', 'codec_gpu': 'h264_nvenc', 'codec_cpu': 'libx264'},
    'AVI': {'extension': '.avi', 'codec_gpu': 'mpeg4', 'codec_cpu': 'mpeg4'},
}

# 分辨率预设
RESOLUTION_PRESETS = {
    '原始分辨率': None,
    '4K (3840×2160)': (3840, 2160),
    '1080P (1920×1080)': (1920, 1080),
    '720P (1280×720)': (1280, 720),
    '480P (854×480)': (854, 480),
    '自定义': 'custom',
}

# CRF档位说明
CRF_DESCRIPTIONS = {
    (0, 10): '无损',
    (11, 18): '高质量',
    (19, 28): '标准',
    (29, 40): '小体积',
    (41, 51): '极限压缩',
}


def get_crf_description(crf: int) -> str:
    """获取CRF档位描述"""
    for (low, high), desc in CRF_DESCRIPTIONS.items():
        if low <= crf <= high:
            return desc
    return '标准'


@dataclass
class VideoInfo:
    """视频信息"""
    path: str
    name: str
    width: int = 0
    height: int = 0
    duration: float = 0.0
    size: int = 0
    fps: float = 0.0
    
    # 处理状态
    status: str = 'pending'  # pending, processing, completed, failed
    progress: int = 0
    error: str = ''
    output_path: str = ''
    cover_path: str = ''
    thumbnail_path: str = ''
    config: Optional['ProcessConfig'] = None  # 独立配置，None表示使用全局配置


@dataclass
class ProcessConfig:
    """处理配置"""
    crf: int = 23
    resolution: Optional[tuple] = None  # None表示保持原始
    custom_width: int = 0
    custom_height: int = 0
    output_format: str = 'MP4'
    mute: bool = False
    export_cover: bool = True
    cover_format: str = 'PNG'  # PNG or JPG
    trim_enabled: bool = False
    trim_start: float = 0.0
    trim_end: float = 0.0
    loop_enabled: bool = False  # 正放+倒放拼接
    output_folder: str = ''


def get_video_info(video_path: str) -> VideoInfo:
    """
    使用FFprobe获取视频信息
    """
    info = VideoInfo(
        path=video_path,
        name=os.path.basename(video_path),
        size=os.path.getsize(video_path) if os.path.exists(video_path) else 0
    )
    
    try:
        ffmpeg = get_ffmpeg_path()
        ffprobe = ffmpeg.replace('ffmpeg', 'ffprobe')
        
        # 如果ffprobe不存在，尝试用ffmpeg获取信息
        if not os.path.exists(ffprobe) and ffprobe != 'ffprobe':
            ffprobe = 'ffprobe'
        
        cmd = [
            ffprobe, '-v', 'quiet',
            '-print_format', 'json',
            '-show_format', '-show_streams',
            video_path
        ]
        
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            
            # 查找视频流
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'video':
                    info.width = int(stream.get('width', 0))
                    info.height = int(stream.get('height', 0))
                    
                    # 解析帧率
                    fps_str = stream.get('r_frame_rate', '0/1')
                    if '/' in fps_str:
                        num, den = fps_str.split('/')
                        info.fps = float(num) / float(den) if float(den) > 0 else 0
                    break
            
            # 获取时长
            format_info = data.get('format', {})
            info.duration = float(format_info.get('duration', 0))
            
    except Exception as e:
        print(f"获取视频信息失败: {e}")
    
    return info


def format_duration(seconds: float) -> str:
    """格式化时长"""
    if seconds <= 0:
        return "00:00"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    if minutes >= 60:
        hours = minutes // 60
        minutes = minutes % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


class VideoProcessor(QThread):
    """视频处理线程"""
    
    # 信号
    progress_updated = pyqtSignal(str, int, str)  # video_path, progress, status_text
    video_completed = pyqtSignal(str, str, str)   # video_path, output_path, cover_path
    video_failed = pyqtSignal(str, str)           # video_path, error
    all_completed = pyqtSignal(int, int)          # success_count, fail_count
    gpu_detected = pyqtSignal(str)                # gpu_status
    log_message = pyqtSignal(str)                 # log_text
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.videos: List[VideoInfo] = []
        self.config = ProcessConfig()
        self.video_configs: Dict[str, ProcessConfig] = {}  # 独立配置
        self.gpu_info: Dict = {}
        self._cancelled = False
    
    def setup(self, videos: List[VideoInfo], config: ProcessConfig,
              video_configs: Dict[str, ProcessConfig] = None):
        """配置处理参数"""
        self.videos = videos
        self.config = config
        self.video_configs = video_configs or {}
        self._cancelled = False
    
    def cancel(self):
        """取消处理"""
        self._cancelled = True
    
    def run(self):
        """执行批量处理"""
        if not self.videos:
            return
        
        # 检测GPU
        self.log_message.emit("检测硬件...")
        self.gpu_info = detect_gpu()
        gpu_status = get_gpu_status_text(self.gpu_info)
        self.gpu_detected.emit(gpu_status)
        self.log_message.emit(f"硬件: {gpu_status}")
        
        success_count = 0
        fail_count = 0
        
        for video in self.videos:
            if self._cancelled:
                break
            
            try:
                # 获取该视频的配置（独立配置或全局配置）
                # 获取配置
                # 1. 优先使用视频独立配置
                # 2. 其次使用 Tab 页面的全局配置 (self.tab._get_config)
                # 注意：这里 self.config 实际上是启动处理时传入的全局配置
                
                # 在之前的代码中，tab 会保存一个全局配置 self.config
                # 但我们需要在 process_videos 内部获取最新的全局配置
                # 或者 process_videos 接受一个 global_config 参数
                
                # 假设 self.tab 可访问，我们优先用 video.config，为空则用 self.tab._get_config()
                # 但由于这是在线程中运行，直接访问 UI 控件不安全。
                # 最好在 start 时传递所有配置。
                
                # 临时方案：假设 self.config 就是全局默认配置（Start时传入）
                cfg = video.config if video.config else self.config
                
                self.progress_updated.emit(video.path, 0, "开始处理...")
                self.log_message.emit(f"处理: {video.name}")
                
                output_path, cover_path = self._process_single_video(video, cfg)
                
                if output_path:
                    video.status = 'completed'
                    video.output_path = output_path
                    video.cover_path = cover_path
                    self.video_completed.emit(video.path, output_path, cover_path)
                    self.log_message.emit(f"完成: {video.name}")
                    success_count += 1
                else:
                    fail_count += 1
                    
            except Exception as e:
                video.status = 'failed'
                video.error = str(e)
                self.video_failed.emit(video.path, str(e))
                self.log_message.emit(f"失败: {video.name} - {e}")
                fail_count += 1
        
        self.all_completed.emit(success_count, fail_count)
    
    def _process_single_video(self, video: VideoInfo, config: ProcessConfig) -> tuple:
        """处理单个视频"""
        temp_dir = tempfile.mkdtemp()
        
        try:
            ffmpeg = get_ffmpeg_path()
            use_gpu = self.gpu_info.get('nvenc_available', False)
            
            # 确定输出路径
            format_config = VIDEO_OUTPUT_FORMATS[config.output_format]
            output_ext = format_config['extension']
            base_name = os.path.splitext(video.name)[0]
            output_path = os.path.join(config.output_folder, f"{base_name}_processed{output_ext}")
            
            # 处理输入（可能需要先裁剪时长）
            input_path = video.path
            
            # 如果启用循环播放，需要特殊处理
            if config.loop_enabled:
                input_path = self._create_loop_video(video, config, temp_dir, ffmpeg, use_gpu)
                if not input_path:
                    raise Exception("创建循环视频失败")
            
            # 构建FFmpeg命令
            cmd = [ffmpeg, '-y']
            
            # 硬件加速（仅NVIDIA）
            if use_gpu and config.output_format in ['MP4', 'MOV']:
                cmd.extend(['-hwaccel', 'cuda'])
            
            # 时长裁剪
            if config.trim_enabled and not config.loop_enabled:
                cmd.extend(['-ss', str(config.trim_start)])
            
            cmd.extend(['-i', input_path])
            
            if config.trim_enabled and not config.loop_enabled:
                duration = config.trim_end - config.trim_start
                cmd.extend(['-t', str(duration)])
            
            # 视频滤镜
            vf_filters = []
            
            # 分辨率处理
            target_res = config.resolution
            if target_res == 'custom':
                target_res = (config.custom_width, config.custom_height)
            
            if target_res and target_res != (0, 0):
                w, h = target_res
                # 裁剪模式：保持比例，裁剪长边
                vf_filters.append(
                    f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
                )
            
            if vf_filters:
                cmd.extend(['-vf', ','.join(vf_filters)])
            
            # 编码器
            codec = format_config['codec_gpu'] if use_gpu and config.output_format in ['MP4', 'MOV'] else format_config['codec_cpu']
            cmd.extend(['-c:v', codec])
            
            # 压缩率
            if use_gpu and config.output_format in ['MP4', 'MOV']:
                # NVENC 参数
                cmd.extend(['-preset', 'p4'])  # 平衡质量和速度
                cmd.extend(['-rc', 'vbr'])     # 可变比特率模式
                cmd.extend(['-cq', str(config.crf)])
            else:
                cmd.extend(['-crf', str(config.crf)])
                cmd.extend(['-preset', 'medium'])
            
            # 静音
            if config.mute:
                cmd.append('-an')
            else:
                # 尝试复制音频流，如果源视频没有音频会自动跳过
                cmd.extend(['-c:a', 'copy'])
            
            cmd.append(output_path)
            
            # 执行FFmpeg
            self._run_ffmpeg_with_progress(cmd, video)
            
            if self._cancelled:
                return None, None
            
            # 导出封面
            cover_path = ''
            if config.export_cover:
                cover_ext = '.png' if config.cover_format == 'PNG' else '.jpg'
                cover_path = os.path.join(config.output_folder, f"{base_name}_cover{cover_ext}")
                
                cover_cmd = [
                    ffmpeg, '-y',
                    '-i', output_path,
                    '-frames:v', '1',
                    cover_path
                ]
                
                subprocess.run(
                    cover_cmd, capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )
            
            return output_path, cover_path
            
        finally:
            # 清理临时文件
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
    
    def _create_loop_video(self, video: VideoInfo, config: ProcessConfig, 
                           temp_dir: str, ffmpeg: str, use_gpu: bool) -> str:
        """创建循环视频（正放+倒放）"""
        input_path = video.path
        
        # 如果有时长裁剪，先裁剪
        if config.trim_enabled:
            trimmed_path = os.path.join(temp_dir, "trimmed.mp4")
            trim_cmd = [
                ffmpeg, '-y',
                '-ss', str(config.trim_start),
                '-i', video.path,
                '-t', str(config.trim_end - config.trim_start),
                '-c', 'copy',
                trimmed_path
            ]
            result = subprocess.run(
                trim_cmd, capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            if result.returncode == 0:
                input_path = trimmed_path
        
        # 生成倒放视频
        self.progress_updated.emit(video.path, 30, "生成倒放视频...")
        reversed_path = os.path.join(temp_dir, "reversed.mp4")
        reverse_cmd = [
            ffmpeg, '-y',
            '-i', input_path,
            '-vf', 'reverse',
            '-af', 'areverse',
            reversed_path
        ]
        
        result = subprocess.run(
            reverse_cmd, capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        if result.returncode != 0:
            return None
        
        # 创建concat文件列表
        self.progress_updated.emit(video.path, 60, "拼接视频...")
        list_file = os.path.join(temp_dir, "filelist.txt")
        with open(list_file, 'w', encoding='utf-8') as f:
            f.write(f"file '{input_path}'\n")
            f.write(f"file '{reversed_path}'\n")
        
        # 拼接
        loop_path = os.path.join(temp_dir, "loop.mp4")
        concat_cmd = [
            ffmpeg, '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', list_file,
            '-c', 'copy',
            loop_path
        ]
        
        result = subprocess.run(
            concat_cmd, capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        return loop_path if result.returncode == 0 else None
    
    def _run_ffmpeg_with_progress(self, cmd: list, video: VideoInfo):
        """运行FFmpeg并解析进度"""
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        # 解析stderr获取进度
        total_duration = video.duration
        
        for line in iter(process.stderr.readline, b''):
            if self._cancelled:
                process.terminate()
                return
            
            line_str = line.decode('utf-8', errors='ignore')
            
            # 解析时间进度
            match = re.search(r'time=(\d+):(\d+):(\d+\.?\d*)', line_str)
            if match and total_duration > 0:
                h, m, s = match.groups()
                current_time = int(h) * 3600 + int(m) * 60 + float(s)
                progress = min(int(current_time / total_duration * 100), 99)
                self.progress_updated.emit(video.path, progress, f"处理中 {progress}%")
        
        process.wait()
        
        if process.returncode != 0:
            # 读取剩余的stderr内容以获取错误信息
            remaining_stderr = process.stderr.read().decode('utf-8', errors='ignore')
            # 提取有用的错误信息
            error_lines = [l for l in remaining_stderr.split('\n') if l.strip() and 'error' in l.lower()]
            error_msg = error_lines[-1] if error_lines else f"FFmpeg返回错误码: {process.returncode}"
            self.log_message.emit(f"FFmpeg错误: {remaining_stderr[-500:]}")
            raise Exception(error_msg)
        
        self.progress_updated.emit(video.path, 100, "完成")


def scan_video_files(folder_path: str) -> List[VideoInfo]:
    """扫描文件夹中的视频文件"""
    videos = []
    
    if not os.path.isdir(folder_path):
        return videos
    
    for filename in sorted(os.listdir(folder_path)):
        filepath = os.path.join(folder_path, filename)
        
        if not os.path.isfile(filepath):
            continue
        
        ext = os.path.splitext(filename)[1].lower()
        if ext in SUPPORTED_VIDEO_FORMATS:
            info = get_video_info(filepath)
            videos.append(info)
    
    return videos
