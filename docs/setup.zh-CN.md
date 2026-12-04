# 安装

[English](setup.md)

使用 Python 3.12 及以上，在源码目录外的独立环境中执行 `python -m pip install '.[test]'`。运行 `python -m pytest` 验证后端，音频测试另需 libopus 和 ffmpeg。

私有配置放 CONFIG_ROOT/projects/ai-passport-assistant，运行和构建产物放 DATA_ROOT/ai-passport。工具必须显式接收这些根路径。不要提交令牌、Wi-Fi 密码、设备镜像或录音。

## 离线实机验证

私有 `server.toml` 使用随机生成的设备令牌和局域网绑定地址。设备令牌与 OpenAI API Key 无关。运行：

```sh
python -m passport_assistant --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml" --audio "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

用 ffmpeg 将保留署名的上游欢迎提示音转换为 `-ar 16000 -ac 1 -f s16le` 的测试文件。它是预置硬件测试语音，不是模型生成的回答。本次局域网版本使用未加密 WebSocket，不应开放到公网；远程使用所需的 WSS 证书配置留到后续。

刷写后，手机连接 `Passport-*` 热点。如果尚未预置后端配置，先打开 `http://192.168.4.1:8080`，填写电脑后端地址和设备令牌，再打开 `http://192.168.4.1` 配置 Wi-Fi。务必先保存后端，再让 Wi-Fi 配网退出设置模式。这两个页面都不需要 OpenAI API Key。

短按 OK 开始录音，再按一次提交，播报时按 OK 取消。UP/DOWN 调音量。待机时长按 OK 进入设置，UP/DOWN 选择，OK 切换语言、进入 Wi-Fi 设置或返回。语言选择不改变录音数据和协议字段。
