# 持续使用 OpenAI 语音问答

[English](openai-live.md)

用户在一次性测试后明确授权持续使用 API。启动原有后端时，用 `--openai-live "$CONFIG_ROOT/projects/ai-passport-assistant/providers.toml"` 替代 `--openai-once` 和 `--attempt-file`。不传入服务选项时仍默认离线，两种 OpenAI 模式互斥。

每次按键提交问题，独立调用一次 `gpt-realtime-2.1-mini`。录音须为 0.12–4.98 秒，回答最多 512 token、12 秒音频。同一后端进程只处理一个问题。待机不调用，失败不自动重试。按 OK 开始录音，再按 OK 提交；回答期间按 OK 取消。屏幕标明声音由 AI 生成。目前不保留多轮上下文。

密钥只留在电脑，不记录或保留录音、文字；日志仅含安全错误分类和 token 总量。原有一次性调用凭据不会修改。需要回到离线时，用原离线命令重新启动。服务应从稳定发布目录运行；通过服务管理器启动时须明确传递所需代理变量。配置、代理和官方 API 资料见[一次性测试指南](openai-once.zh-CN.md)。

已通过重复提问、失败后再次按键恢复的自动测试。真实 API 和设备播放结果另见[硬件验收](hardware-validation.md)。持续模式按照用户授权允许持续产生费用，不设置总金额承诺。
