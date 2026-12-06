# “你好肥鱼”唤醒模型需求

[English](wake-word-request.md)

这是已整理的模型需求，**尚未提交定制、下单或安装模型**。

- 项目：[AI Passport DeepSeek Maid](https://github.com/runchengxie/ai-passport-deepseek-maid)，个人鲸鱼娘语音伙伴。
- 首选唤醒词：**你好肥鱼**，拼音 `ni hao fei yu`，四个音节，声调为 `nǐ hǎo féi yú`；角色昵称为“大肥鱼”。
- 平台：ESP32-C3、无 PSRAM、16 kHz 单声道、ESP-SR2.4.7；需要 **WakeNet9s 兼容模型**，明确 SDK 兼容性与许可信息。
- 当前模型：`wn9s_nihaoxiaozhi`，新模型验收前保留。
- 资源预算：取得模型后实测体积、堆与 CPU，保持既有程序／资源分区和完整透明动画，不能套用 S3 模型数据。

## 获取路径

乐鑫的[社区 TTS 需求入口](https://github.com/espressif/esp-sr/issues/88)允许附现有项目链接／介绍，或具有足够支持的建议，但不保证这个词或所需9s版本交付。[定制流程](https://docs.espressif.com/projects/esp-sr/en/latest/esp32/wake_word_engine/ESP_Wake_Words_Customization.html)另有 TTS／真人语料方案，费用需与供应方沟通。[ESP-SR 官方仓库](https://github.com/espressif/esp-sr)列明9s适用于 C3。

尚未联系供应商、公开提交需求、上传样本或购买服务。持续对话 API 授权不等于训练采购授权。

## 安装前验收

取得可校验的模型文件、兼容推理接口和固定源码／构建记录。测量初始化、反复加载、堆／最大连续块及 CPU，并保留动画。按明确样本数测试安静／噪声、近／远距离、日常对话和播放时的误唤醒、取消后重新启用，以及模型失败时的按键兜底。不会用持续上传环境声音替代本地检测。

## 可公开提交的需求正文草案

> 希望申请“你好肥鱼”（nǐ hǎo féi yú）唤醒词，用于上方开源个人鲸鱼娘项目。硬件为 ESP32-C3，无 PSRAM，ESP-IDF6.1.1、ESP-SR2.4.7、16 kHz 单声道。请确认能否交付 WakeNet9s 兼容模型，以及模型文件、推理接口、SDK 版本、分发许可和费用。当前保留 `wn9s_nihaoxiaozhi`；取得模型后会验证资源、识别率、误唤醒和失败回退。

这段是待用户决定是否提交的公开文字，不含账号、密钥、录音或设备身份。没有可用模型时，正式唤醒口令仍为“你好小智”。
