# 自选 GPT-Live 播报音色

[English](gpt-live-voice.md)

这个可选语音层使用 `gpt-live-1.1`，以你私有配置的描述生成音色朗读答案。Realtime 仍负责理解麦克风音频并生成文字答案，也可按需搜索；不会先生成旧音色的语音。这是一套按键问答流程，尚未实现完整双工 GPT-Live 对话。

## 配置

保留现有[语音服务配置](openai-live.zh-CN.md)。按官方[描述生成音色指南](https://developers.openai.com/api/docs/guides/custom-voices#create-a-voice-from-a-description)创建自己的成年音色，私下保存返回的 JSON 元数据。描述生成音色只能用于 GPT-Live，不能直接用于 Realtime。不要公开音色 ID 或他人的私有元数据。

在元数据旁放置私有的 `voice-selection.toml`：

```toml
[selection]
model = "gpt-live-1.1"
voice_metadata_file = "voice.json"
```

元数据是创建音色时返回的内容，包含 `id`、`type = "prompt"` 和原始 `prompt`。私有配置应仅允许所有者访问。在原有 `--openai-live` 命令后添加：

```sh
--gpt-live-voice-selection "$CONFIG_ROOT/projects/ai-passport-assistant/voice-selection.toml"
```

搜索仍需单独添加 `--web-search --search-report ...`。报告输出不得覆盖配置、音频或所选音色输入，包括别名路径。沿用原有服务密钥，不在音色选择配置或设备上放第二份密钥。服务运行时仍需显式继承必要的代理环境变量；代码从稳定发布目录运行。

## 使用与限制

每次按键提交的问答相互独立。原有60秒录音上限、取消和音量控制保持不变。私有 GPT-Live 音色在电脑上选择，设备上原有 Realtime 音色／风格菜单不会改变这款自定义音色。移除新参数即可回到原有 Realtime 语音模式。

每个短答案建立一次新的 GPT-Live 会话，使用 `store: false`、16kHz单声道PCM，不启用委托工具；仅将生成的答案文字交给语音层。音频编码后流向设备，检测到1.2秒安静后关闭；没有后续音频帧时也能结束。这种实验性静音判断可能影响特别长的停顿。会话总时限45秒，启动／首次讲话时限10秒，正常关闭时限8秒。输出最长24秒，输入文字最多200字符。取消时请求关闭，最多等待2秒完成收尾，再关闭连接；没有后台空闲收费会话或自动重试。原有后端整体响应时限仍然适用。

语音会话按时长计费，推理和搜索另计。本地日志仅记录脱敏分类、token总量和成功关闭的语音会话时长，不保存问题、答案或录音。生成音频不等于已经验证设备听感或双工能力，实际观察结果见[硬件验证记录](hardware-validation.md)。
