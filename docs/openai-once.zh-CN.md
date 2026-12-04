# 一次 OpenAI 语音测试

[English](openai-once.md)

此模式须明确启用，只允许调用一次 `gpt-realtime-2.1-mini`。沿用现有固件和局域网后端，OpenAI 密钥只保存在电脑私有配置里。模型直接理解音频，不额外调用转写或 Speech API。

录音须为 0.12–4.98 秒（2–83 个 Opus 帧）。后端把单声道 PCM16 从 16 kHz 转为 24 kHz，关闭自动语音分段，确认服务接受 512 token 输出上限，随后提交录音并只请求一次回答。服务连接在设备播放前关闭。输出最多 12 秒，转回 16 kHz，按设备播放速度发送。不保存录音或文字内容。

在原离线启动命令后加上：

```sh
--openai-once "$CONFIG_ROOT/projects/ai-passport-assistant/providers.toml" \
--attempt-file "$DATA_ROOT/ai-passport/runtime/openai-once/attempt.json"
```

先创建私有运行目录。`providers.toml` 的 `[openai]` 节需要 `api_key`；可选 `voice` 为 `marin` 或 `cedar`；服务地址仅支持官方 `https://api.openai.com/v1`。兼容已有未使用的模型字段；本次获准测试的模型由代码固定。

后端在连接服务前，以独占方式创建调用凭据文件。成功、失败、取消或进程退出均不会删除。后续轮次以及使用同一路径重启后，均恢复离线播报。未经用户重新授权，不得删除文件或换路径来重试。崩溃可能留下 `reserved` 状态，同样阻止再次调用。文件仅记录模型、结果、白名单错误分类和 token 总量，不包含密钥、音频和文字。

用户授权一次测试，目标费用低于 US$0.10。时长和 token 上限用于控制费用，并非服务端美元硬限额。实际费用和模型可用性取决于账户；失败也可能产生部分费用。不自动重试或开启持续收费对话。测试时须向用户说明声音由 AI 生成。

官方资料（2026-12-04 核对）：[对话流程](https://developers.openai.com/api/docs/guides/realtime-conversations)、[WebSocket 认证](https://developers.openai.com/api/docs/guides/voice-websockets?api=realtime)、[客户端事件](https://developers.openai.com/api/reference/resources/realtime/client-events)、[模型价格](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini)。

首次实机调用失败，未取得回答或用量回执。只读检查经电脑代理能访问模型，直连探测失败；后台服务没有继承终端的代理变量。部署现已明确传递所需代理环境。原调用凭据保留，再次语音调用需要重新授权。真实 AI 播放验收仍待完成。自动测试注入模拟连接，不产生付费请求。多轮对话、远程 WSS 和继承的英文固件提示不在本次测试范围内。

通过用户服务管理器启动时，应明确传递启动环境所需的 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY` 及小写版本，并传递 `NO_PROXY`/`no_proxy`。systemd 用户服务不会自动继承当前终端环境。代理值可能包含凭据，不得输出。允许生成调用前，先以只读请求检查网络和模型访问。
