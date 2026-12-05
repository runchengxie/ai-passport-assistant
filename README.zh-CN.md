# AI Passport Assistant

[English](README.md)

一个面向 **FoloToy AI Passport** 的实验性语音终端。按下按钮说话，通过工牌扬声器听取回答，屏幕上的动画角色会随状态变化。后端运行在电脑上，设备本身不运行大语言模型。

项目提供离线音频测试、需明确开启的 OpenAI 语音问答、按需网页搜索，以及用于私有自选音色的可选 GPT-Live 语音层。第一版 GPT-Live 负责朗读既有问答／搜索后端的答案，尚未实现完整双工对话。每次提问相互独立。实际观察结果和未完成检查见[硬件验证记录](docs/hardware-validation.md)。

## 开始使用

1. 按[配置指南](docs/setup.zh-CN.md)安装 Python 后端、音频依赖并配置设备。离线模式不会调用模型。
2. 固件安装目前是手动开发者流程，尚无一键安装器。写入前阅读[恢复指南](docs/recovery.zh-CN.md)，创建自己的已验证完整备份和可信发布清单，并保护设备身份分区。
3. 按需开启[付费语音问答](docs/openai-live.zh-CN.md)、[网页搜索](docs/web-search.zh-CN.md)或[自选 GPT-Live 音色](docs/gpt-live-voice.zh-CN.md)。API Key 仅保存在电脑上。

固件目标为 AI Passport ESP32-C3，使用 ESP-IDF6.1.1。开发时安装 `.[test]` 后运行 `python -m pytest`；另见[架构](docs/architecture.md)、[桌宠操作](docs/companion-ui.zh-CN.md)及[固件改动](docs/firmware-changes.md)。

## 使用范围与许可

后端适用于可信局域网；设备到后端默认使用带身份验证的明文 WebSocket。云端 API 按量收费，需要明确配置后开启。项目不包含原厂设备备份、身份数据、个人配置、私有自定义音色 ID 或运行时录音。

自有代码采用 [MIT 许可](LICENSE)。引入组件保留原有 MIT／Apache-2.0 许可与声明。鲸鱼娘素材单独提供，遵守已记录的 **CC BY-NC-SA4.0** 条件；代码许可不授予这些素材的商业使用权。详见[许可与署名](docs/licensing.zh-CN.md)及 [NOTICE](NOTICE)。

[可选连续对话与语音备忘](docs/companion.zh-CN.md)。

[B1 基础拆分与可选 WakeNet 实验](docs/wakenet-analysis.zh-CN.md)

[独立 B1 固件与紧凑资源布局](docs/standalone-firmware.zh-CN.md)

[请求隔离、性能诊断与可选自动提交](docs/voice-experience.zh-CN.md)
