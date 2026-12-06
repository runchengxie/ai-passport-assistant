# USB 有线传输实验

[English](usb-transport.md)

显式选择的 USB 实验固件已实现语音通道并能为 ESP32-C3 编译。**实际 USB 音频验收仍待完成，当前设备安装的固件仍使用 Wi-Fi**，正常使用继续走原路径。

ESP32-C3 的[固定 USB Serial/JTAG 接口](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html)支持双向串口，不能直接成为标准 USB 声卡或网卡。桥接程序把已有 JSON 与二进制 Opus 消息转给现有、带认证的后端。

## 电脑桥接

需要 Linux/POSIX、现有 Python 环境及实现[分帧协议](superpowers/specs/2026-12-06-usb-transport-design.md)的固件。先关闭所有串口监视器。独占打开阻止后续打开，不会赶走已经持有端口的程序。必须明确指定设备。程序不发送重置或调制解调器控制命令，但打开串口仍可能有设备与驱动相关的影响。

```sh
PYTHONPATH=backend python -m passport_assistant.usb_bridge \
  --port /dev/ttyACM0 --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml"
```

命令不启动后端，沿用配置中的绑定地址、令牌和端口；通配地址改用回环。TLS 使用已有证书作为信任来源，并要求证书身份匹配。不向串口发送令牌，不自动重放，不保存文字或音频。新的设备握手会明确创建新后端会话；桥接退出或拔线后仍需重启桥接。

单条消息最多 4096 字节，串口每次读取 256 字节，WebSocket 接收帧队列高水位为 4 帧，每次发送／写入限时 5 秒。短写从剩余位置重试；断线、超时或取消后结束两个方向并尝试恢复串口设置。CRC32 检查传输损坏，不提供身份认证；USB 依赖物理接入信任。

有界解码器丢弃启动杂字节、错误头部、校验失败和非法 UTF-8。但是**长度字段损坏且仍在合法范围内**时，需要收到声明长度的数据后才可能恢复；没有半帧超时，不能保证紧接着的有效帧立即被找回。重启桥接会清空解析状态。正式设备接入必须明确处理这一策略。应用日志必须移出数据通道，杂字节恢复不能替代日志复用协议。

## 验证范围

`tests/test_usb_transport.py` 比较 Python 与实际 C++ 头文件的分帧结果，覆盖 4096 字节消息、分片、损坏、超长／未知头部和非法 UTF-8。`tests/test_usb_bridge.py` 使用伪串口和本机临时服务，验证双向消息、已有后端请求编号、取消、旧音频隔离、下一轮回复、握手失败、拔线、短写、串口／WebSocket 背压超时、取消及设置恢复。未使用付费模型或实际设备。

普通 Wi-Fi 固件不选择 USB 驱动。USB 实验版使用 6144 字节工作任务栈、固定编解码缓冲、各 512 字节收发环形缓冲，以及最多 8 条、合计 8192 字节的发送队列和一条正在发送的消息。这些是设计预算，不是目标设备峰值堆或栈实测。

## 设备实验版

使用标准板级构建命令选择 `ai-passport-standalone-usb`，沿用 `wn9s_nihaoxiaozhi` 模型。这是明确选择的实验固件，不自动切换 USB／Wi-Fi。关闭应用控制台，避免日志混入数据；不启动 Wi-Fi，界面显示“USB 有线”，设置中不提供配网。保留既有分区、NVS 和 CardID，按已验证的完整备份／仅写主程序流程安装。

```sh
cd firmware
python scripts/build.py folotoy/ai-passport --name ai-passport-standalone-usb \
  --language en-US --wake-word wn9s_nihaoxiaozhi
```

独立任务持有驱动，主任务与音频任务只入队。短写采用每帧 500 毫秒截止时间。关闭设备连接时解除回调，不等待收发任务；旧任务退出前，驱动所有权保护拒绝重叠打开。实际任务的 SDK 桩测试覆盖短写、主机停读、队列上限、初始化／创建任务失败和快速关闭重开。USB 与普通 Wi-Fi 目标构建结果保留在任务的外部验证记录。

设备消息使用[设备设计](superpowers/specs/2026-12-06-usb-device-design.md)中的 8 字节 `UL2` 会话封装，可用应用消息为 4088 字节。新连接编号过滤旧下行数据；桥接收到新握手后替换后端会话，并在切换前完成已开始发送的旧帧。桥接仍兼容原先离线测试的无封装消息。

USB SOF 只代表电脑已连接，不代表桥接程序已打开。任务检测物理拔线；只关闭电脑程序，可能要等下一次有界发送或原有空闲超时才能发现。不能把电脑测试当作无缝重连或 60 秒设备可靠性。实际语音、长录音、长回复、取消、拔插，以及堆、栈和吞吐仍待设备接回后测量。
