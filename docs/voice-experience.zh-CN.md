# 请求隔离、性能诊断与可选免按键实验

[English](voice-experience.md)

独立固件现在会与后端协商请求编号。收到取消确认后，可保留连接和已经完成的对话历史，并丢弃旧请求迟到的音频与文字。旧后端继续使用原来的原始 Opus 协议，取消后仍会重连并重置连接内历史。这些功能有主机测试和固件编译验证；真实唤醒效果、电流与恢复演练仍需设备验收。

## 交互与兼容

说“你好小智”，等到“聆听中”再说问题，按 OK 提交。语音唤醒可选，默认关闭。取消带编号的请求后，会短暂显示“取消中”，必须收到匹配编号且带 `cancelled:true` 的 `tts.stop` 才允许重新录音。自然播放结束不能代替取消确认。三秒内未确认就关闭连接；网络、协议及队列错误也保留重连兜底。

只有独立固件声明 `hello.features.turn_ids:true`，服务端确认后才启用。控制和回答携带严格递增的正整数 32 位 `request_id`；音频格式为 `PAT1`、四字节大端编号、1–1275 字节 Opus。双方拒绝非法或超前编号，忽略旧请求。编号溢出前设备会重连。未协商时，原有 WebSocket 与 MQTT 控制格式不变。无需更改分区、CardID 或现有资源格式。

## 可选自动提交

这里使用的是后端**能量检测**，不是神经网络 VAD 或语音识别。需要同时打开独立固件中的“自动提交”，以及指定后端配置的 `[server] auto_submit_enabled = true`。服务端还必须声明 `endpointing:"energy-v1"`，否则仍需手动提交。两端默认均关闭；本次工作不修改运行中的服务，也不启用付费调用。

默认 RMS 门限 450、连续有效语音至少 300 毫秒、尾部静音 900 毫秒、无语音超时 8000 毫秒。可选后端参数为 `endpoint_rms`、`endpoint_min_speech_ms`、`endpoint_silence_ms`、`endpoint_no_speech_ms`，非法或过大值会被拒绝。环境噪声可能被这个简单检测器误判；日常启用前应先用真实语音做受控实验。

后端先发送带编号及 `automatic:true` 的 `listen.stop` 确认收音边界，再开始回答。设备停止并丢弃本地尾部录音。自动与手动提交同时发生时，只调用一次模型。开启此功能后，未检测到足够语音的请求，包括在静音阶段手动提交，都会提示未检测到语音，不调用模型。仍可取消，最长录音限制仍为 60 秒。

## 功耗控制

独立固件设置支持关闭／开启语音唤醒，以及从不／30／60／120 秒待机熄屏；默认从不熄屏。超时后降低背光并暂停动画解码，按键或有效唤醒可恢复，保留已显示的回答。网络及已开启的唤醒检测继续运行，因此这不等于深度睡眠。背光调整是临时的，不覆盖已保存亮度。

`wake_mode` 从原有 `wake` 布尔值迁移。只有明确支持充电状态检测的板子才能使用“仅充电时唤醒”。当前 AI Passport 的 CW2017 驱动没有可靠的充电状态或检测引脚，因此菜单跳过该模式。未知充电状态不会开启此模式，也不会根据电压猜测。

## 先测量，再判断收益

诊断固件输出数字化 `PassportTrace`，包含启动、连接、请求编号与设备单调时钟。后端设置 `[server] diagnostics_enabled = true` 后输出不含内容的 `PassportBackend`。原有 `PassportPerf` 提供 CPU、堆及栈最低余量。报告工具忽略其他日志，不保存录音、转写或令牌；但其他组件可能输出额外信息，因此原始串口日志仍应私下保存。

设备记录唤醒、开始／结束录音、上传结束、回答开始、首包音频、首次驱动写入、播放排空和取消。首次驱动写入的观察点在 `OutputData` **之前**，不是实际出声时间。后端记录模型处理、首包音频、取消，以及所选管线能提供的 ASR／LLM／合成阶段。无法暴露内部阶段的提供方会显示覆盖不足。设备与服务器时钟不同，不能相减其绝对值来声称网络延迟。

在项目 Python 环境运行，输出放到数据目录：

```sh
export PASSPORT_EXPERIMENT="$DATA_ROOT/ai-passport/experiments/my-voice-validation"
mkdir -p "$PASSPORT_EXPERIMENT"
python tools/analyze_performance.py "$PASSPORT_EXPERIMENT/serial.log" \
  "$PASSPORT_EXPERIMENT/backend.log" --json "$PASSPORT_EXPERIMENT/performance.json" \
  --csv "$PASSPORT_EXPERIMENT/performance.csv"
PYTHONPATH=backend python tools/voice_stress.py --cycles 100 \
  --output "$PASSPORT_EXPERIMENT/mock-stress.json"
python tools/recovery_audit.py "$PASSPORT_BACKUP_DIR/flash-full.bin" \
  --expected-sha256 "$PASSPORT_BACKUP_SHA256" --output "$PASSPORT_EXPERIMENT/recovery-audit.json"
```

报告路径必须是新文件，工具拒绝覆盖已有数据。报告给出最小／中位／p95／最大值、阶段覆盖率、非法与重复记录数，并排除起止状态不同的 CPU 区间。缺失数据不会当作零。压力工具仅创建本机临时服务器和模拟提供方，不接受远程地址或凭证，在同一连接反复验证正常回答、取消、历史保留与旧包隔离。其耗时是主机模拟结果，不代表 C3 延迟或编解码性能。

恢复审计只读取明确选择的完整 8 MiB 备份，并与独立保留的 SHA-256 比较；不打开串口、不写设备，始终标记实机恢复未验证。后续设备身份核对与受控恢复请按原有[恢复流程](recovery.zh-CN.md)执行。

## 仍需实机验收

本次没有可用串口设备。需采集关闭／开启唤醒时的待机、录音、等待、播放、重连日志，测试 60 秒录音、反复唤醒与取消，记录最大连续可用堆、栈余量、误唤醒与电流，并注明距离、背景噪声和样本数。还要验证熄屏恢复、后端断线、无语音和自动／手动提交竞态。恢复演练只能使用原设备与独立校验的备份；文件校验一致不能替代恢复演练。
