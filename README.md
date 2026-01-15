# 多功能媒体工具 (Multi-Media Master)

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![PyQt6](https://img.shields.io/badge/PyQt-6.0+-green.svg)

一个强大且易用的本地媒体处理工具箱。集成视频处理、音频合并、GIF转换、图片压缩等多种功能，基于 ffmpeg 和 NVIDIA 硬件加速技术，主要是为了解决自己工作中的一些痛点，目前打包了一个win版本的，mac版本的可以自己编译打包。或者联系我打包也可以。

<img width="1100" height="880" alt="image" src="https://github.com/user-attachments/assets/c4d6d846-4e2f-47d5-a7af-92cf1ac34c01" />

## ✨ 核心功能

*   **⚡ 硬件加速**: 自动检测 NVIDIA 显卡，利用 NVENC 核心极速转码。
*   **🎬 视频批处理**: 格式转换、CRF 智能压缩、分辨率调整、静音、时长裁剪、倒放+正放循环。
*   <img width="1100" height="850" alt="image" src="https://github.com/user-attachments/assets/806fad33-9d9c-428a-875e-eb60e070cbd2" />

*   **🎵 音频合并**: 支持 MP3/WAV/FLAC 等多格式无损合并，可视化波形进度。
*   <img width="1100" height="850" alt="image" src="https://github.com/user-attachments/assets/ede76a6f-2446-4331-a420-365cafda14e2" />

*   **🖼️ 全能压缩**: 智能压缩图片 (JPG/WebP/PNG)、视频 (H.264/H.265) 和 GIF，大幅缩减体积。
*   <img width="1100" height="850" alt="image" src="https://github.com/user-attachments/assets/16445d2a-ec28-4b34-af77-7014f948d9ac" />

*   **🎞️ GIF 转换**: 视频转高质量 GIF/WebP 动图，支持色彩抖动优化。
*   <img width="1100" height="850" alt="image" src="https://github.com/user-attachments/assets/57cc9395-6698-4e45-a00c-9e71224f1906" />


## 🛠️ 安装说明

### 环境要求
*   Windows 10/11
*   Python 3.8+
*   FFmpeg (已内置或系统环境变量)

### 源码运行
1.  **克隆仓库**
    ```bash
    git clone https://github.com/yourusername/multimedia-master.git
    cd multimedia-master
    ```

2.  **安装依赖**
    ```bash
    pip install -r requirements.txt
    ```

3.  **运行程序**
    ```bash
    python main.py
    ```

## 📦 编译打包

使用 PyInstaller 生成单文件可执行程序：

```bash
python build.py
```
生成的 `多功能媒体工具.exe` 将位于 `dist/` 目录下。

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！详细规范请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 📄 开源协议

本项目采用 [MIT License](LICENSE) 开源协议。
