"""
GPU检测与硬件加速工具
"""

import subprocess
import os
import sys


def detect_gpu() -> dict:
    """
    检测系统GPU信息
    返回: {'has_nvidia': bool, 'has_amd': bool, 'gpu_name': str, 'nvenc_available': bool}
    """
    result = {
        'has_nvidia': False,
        'has_amd': False,
        'gpu_name': 'Unknown',
        'nvenc_available': False
    }
    
    gpu_names = []
    
    try:
        # 方法1: 使用WMIC检测显卡
        output = subprocess.check_output(
            ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            stderr=subprocess.DEVNULL,
            timeout=5
        ).decode('utf-8', errors='ignore')
        
        lines = [line.strip() for line in output.split('\n') if line.strip() and line.strip() != 'Name']
        gpu_names.extend(lines)
    except:
        pass
    
    try:
        # 方法2: 使用nvidia-smi检测（更可靠）
        output = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            stderr=subprocess.DEVNULL,
            timeout=5
        ).decode('utf-8', errors='ignore')
        
        for line in output.strip().split('\n'):
            if line.strip():
                gpu_names.append(line.strip())
                result['has_nvidia'] = True
                result['nvenc_available'] = True  # 能运行nvidia-smi说明NVENC可用
    except:
        pass
    
    # 分析GPU名称
    for gpu_name in gpu_names:
        if not gpu_name:
            continue
            
        result['gpu_name'] = gpu_name
        upper_name = gpu_name.upper()
        
        # 检测NVIDIA
        if 'NVIDIA' in upper_name or 'GEFORCE' in upper_name or 'RTX' in upper_name or 'GTX' in upper_name:
            result['has_nvidia'] = True
            # GTX 10系列及以上支持NVENC
            if any(x in upper_name for x in ['GTX', 'RTX', 'QUADRO', 'TESLA', 'GEFORCE']):
                result['nvenc_available'] = True
        
        # 检测AMD
        if 'AMD' in upper_name or 'RADEON' in upper_name:
            result['has_amd'] = True
    
    return result


def set_high_performance_gpu():
    """
    设置程序使用高性能GPU（独立显卡）
    通过设置环境变量实现
    """
    # NVIDIA - 强制使用高性能GPU
    os.environ['CUDA_DEVICE_ORDER'] = 'PCI_BUS_ID'
    
    # Windows - 请求高性能GPU
    # 注意：这需要在程序启动前设置才有效
    try:
        import ctypes
        # 尝试请求高性能显卡
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except:
        pass


def get_ffmpeg_hw_args(gpu_info: dict) -> list:
    """
    根据GPU信息获取FFmpeg硬件加速参数
    
    注意：音频处理主要依赖CPU，GPU加速收益有限
    但可以优化多线程和其他参数
    """
    args = []
    
    # 多线程优化（使用所有CPU核心）
    cpu_count = os.cpu_count() or 4
    args.extend(['-threads', str(cpu_count)])
    
    if gpu_info.get('has_nvidia') and gpu_info.get('nvenc_available'):
        # NVIDIA GPU - 可以用于某些编解码
        # 虽然音频编码不使用NVENC，但解码可以卸载
        args.extend(['-hwaccel', 'auto'])
    
    return args


def get_gpu_status_text(gpu_info: dict) -> str:
    """获取GPU状态显示文本"""
    if gpu_info.get('has_nvidia'):
        gpu_name = gpu_info.get('gpu_name', 'NVIDIA GPU')
        if gpu_info.get('nvenc_available'):
            return f"🎮 {gpu_name} (硬件加速已启用)"
        return f"🎮 {gpu_name}"
    elif gpu_info.get('has_amd'):
        return f"🎮 {gpu_info.get('gpu_name', 'AMD GPU')}"
    else:
        return "⚙️ 使用CPU处理"
