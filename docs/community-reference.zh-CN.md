# 社区参考与界面优化方向

[English](community-reference.md)

保留透明鲸鱼娘和现有浅色配色，优先改善静态信息层级，再考虑新动画或框架。以下来源于 2026-12-06 检查，是具体思路的参考，不代表已兼容本固件或带来实测收益。

## 界面方案

当前设置已经是四行静态分页，但只用 `>` 标记选中项，没有页码。普通字幕仍循环滚动，继承的状态标签也可能滚动。第一阶段建议：

- 固定显示短状态，以文字配合克制的状态色，不单靠颜色。
- 操作提示与回复分开：待机开始、录音手动／自动提交、播放打断，严格跟随真实设置。
- 设置页增加页码与淡色选中背景，使用现有 LVGL 控件。
- 长回答采用明确的静态分页。实施前需解决上下键与原有待机操作的分工，不能悄悄截断回答或更改按键。
- 唤醒和连接小标志只在状态变化时刷新。真实通道接入前不显示 USB 已连接；后端没有提供实际搜索事件时，不模拟“正在联网”。

保持 240×320、透明度、角色尺寸、英文默认和中文目录。不新增全屏缓冲、字体族、背景图或阴影。新增控件仍需测量内存与栈。视觉预览是提案，不是实机显示或可用性验收。

## 可参考项目

| 项目 | 值得参考 | 兼容边界 |
|---|---|---|
| [FoloToy/ai-passport](https://github.com/FoloToy/ai-passport) | 同板驱动、三键导航、轻量应用 | MIT；保留自己的身份、分区与恢复约定，不能照搬烧录命令 |
| [FoloToy 适配](https://github.com/FoloToy/folo-ai-passport-xiaozhi)、[小智上游](https://github.com/78/xiaozhi-esp32) | 当前继承来源，持续对照驱动和音频／连接生命周期修复 | 支持多种开发板，不代表每项功能都支持 C3 |
| [LVGL](https://github.com/lvgl/lvgl) | 焦点样式、静态分页、局部刷新、电脑预览 | 当前外部构建固定 9.5.0；渲染一致性以该版本源码为准 |
| [ai-passport-learning](https://github.com/sawzhang/ai-passport-learning) | 同板启动器、导航、UI 与逻辑分离 | MIT；文档使用 IDF5.5.3，不能直接迁入我们的 6.1.1 工程 |
| [ranshuo-ICer/AI-Passport](https://github.com/ranshuo-ICer/AI-Passport) | 三键应用、伴随页面、分片传输 | MicroPython／BLE 架构；未建立完整许可及录音／长期稳定性的复用依据 |
| [ESP-Brookesia](https://github.com/espressif/esp-brookesia) | 应用生命周期、共享服务、电脑模拟 | Apache-2.0；适合参考架构，没有证据表明整体迁入能节省这块 C3 的资源 |
| [ESP-IDF USB 示例](https://github.com/espressif/esp-idf/tree/v6.1.1/examples/peripherals/usb_serial_jtag/usb_serial_jtag_echo) | Serial/JTAG 驱动与回传 | [固定接口](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html)，不是标准 USB 声卡或网卡 |
| [ESP-SR](https://github.com/espressif/esp-sr)、[唤醒词申请入口](https://github.com/espressif/esp-sr/issues/88) | WakeNet9s 与模型获取 | 不保证“你好肥鱼”9s 模型交付；参见[已准备的需求](wake-word-request.zh-CN.md) |

## 底层推进顺序

音频输入复用已合并；主机负载中分配次数降低，但峰值数据缓冲不变。有界渲染已有采样像素等价证明，替换正式 32,256 字节缓冲前，还需 LVGL 生命周期接入、明确失败返回和 C3 并发验证。输出内存池必须包含仍在播放的缓冲所有权，并在唤醒恢复前释放；通用内存池演示不足以验收。

电脑端实时 60 秒回环已通过；设备约 36 秒断连但未记录到 Wi-Fi 断开原因，仍是未解决问题。功耗等待测量设备。USB 是独立实验，上述社区项目都不能代替本机吞吐或续航实测。
