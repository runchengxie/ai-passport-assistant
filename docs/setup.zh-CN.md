# 安装

[English](setup.md)

使用 Python 3.12 及以上，在源码目录外的独立环境中执行 `python -m pip install '.[test]'`。运行 `python -m pytest` 验证后端，音频测试另需 libopus 和 ffmpeg。

私有配置放 CONFIG_ROOT/projects/ai-passport-assistant，运行和构建产物放 DATA_ROOT/ai-passport。工具必须显式接收这些根路径。不要提交令牌、Wi-Fi 密码、设备镜像或录音。
