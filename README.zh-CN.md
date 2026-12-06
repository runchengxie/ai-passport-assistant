# AI Passport DeepSeek Maid

[English](README.md)

把 **FoloToy AI Passport** 变成一个小小的鲸鱼娘语音伙伴。按一下按钮，或者用支持的唤醒词叫醒她，说句话，就能听到回答，屏幕上的鲸鱼娘也会做出反应。

卡片负责听、说和显示动画；电脑运行后端，连接你选择的 AI 服务。“DeepSeek 鲸鱼娘”是角色主题，实际对话模型可以按配置选择。

**[体验网页 Demo](https://runchengxie.github.io/ai-passport-deepseek-maid/)** · **[配置指南](docs/setup.zh-CN.md)** · **[文档目录](docs/README.zh-CN.md)**

## 能做什么？

- 按键或本地语音唤醒，可选择说完后自动提交。
- 聊天时显示鲸鱼娘的表情和动画。
- 按需开启联网搜索、对话上下文和明确保存的语音备忘。
- 使用 Wi-Fi，也可以尝试单独的 USB 桌面固件。

## 从哪里开始？

| 你的情况 | 下一步 |
|---|---|
| 先看看是什么 | [打开 Demo](https://runchengxie.github.io/ai-passport-deepseek-maid/)，不用设备或账号。 |
| 已经有 AI Passport | 按[配置指南](docs/setup.zh-CN.md)操作，先跑固定回复的离线测试。 |
| 想自己修改 | 看[开发指南](docs/development.zh-CN.md)和[文档目录](docs/README.zh-CN.md)。 |

实际使用需要 AI Passport、电脑和 USB 线。真实对话还需配置你自己的模型服务，费用按服务方规则计算；网页演示和离线播放测试不会调用模型。

目前安装固件仍需手动操作。烧录前，**先按[恢复指南](docs/recovery.zh-CN.md)备份设备**。

## 现在做到哪一步了？

Wi-Fi 真实对话和 USB 固定回复已通过实机操作验证，包括 60 秒录音上限及超时后重试；USB 长回复和打断也已通过。项目仍在实验阶段：一次切换后端后的异常重启正在排查；续航、长时间高强度使用，以及“你好肥鱼”定制唤醒模型还需完善。详见[测试记录与当前限制](docs/validation-status.zh-CN.md)。

代码采用 [MIT 许可](LICENSE)，鲸鱼娘美术素材遵循 **CC BY-NC-SA 4.0**。详见[许可与署名](docs/licensing.zh-CN.md)。
