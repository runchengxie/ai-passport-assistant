# AI Passport DeepSeek Maid

[English](README.md)

面向 **FoloToy AI Passport** 的 DeepSeek 鲸鱼娘主题语音伙伴。设备负责唤醒、录音、播放和角色动画，电脑后端负责对话模型与语音服务。支持按键交互，以及需两端开启的“唤醒 → 说话 → 自动提交 → 回答”。

当前后端提供离线测试、OpenAI 语音问答、自选 GPT-Live 音色、按需搜索和可选会话／备忘功能；项目名表示角色主题，模型仍由服务配置选择。实机已通过基础画面、按键和唤醒后自动提交的模拟回复验证；真实模型、准确率、续航与长时间稳定性应分别验收。另见[语音体验验证记录](docs/voice-experience.zh-CN.md)、[硬件记录](docs/hardware-validation.md)和[项目命名兼容说明](docs/project-identity.zh-CN.md)。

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

[专用固件内存优化与流式渲染实验](docs/performance-analysis.zh-CN.md)

[优化与验证进展](docs/optimization-follow-up.zh-CN.md)

[USB 桥接实验](docs/usb-transport.zh-CN.md) · [社区参考与界面方案](docs/community-reference.zh-CN.md)
