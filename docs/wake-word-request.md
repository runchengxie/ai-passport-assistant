# Custom wake-word brief: 哈喽肥鱼

[简体中文](wake-word-request.zh-CN.md)

This is a prepared model request, **not a submitted order or an installed model**.

- Project: [AI Passport DeepSeek Maid](https://github.com/runchengxie/ai-passport-deepseek-maid), personal whale voice companion.
- Preferred phrase: **哈喽肥鱼**, pinyin `ha lou fei yu`, four syllables. Character nickname: 大肥鱼.
- Target: ESP32-C3, no PSRAM, 16 kHz mono, ESP-SR2.4.7; require a **WakeNet9s-compatible** artifact and explicit SDK compatibility/licensing information.
- Existing factory model: `wn9s_nihaoxiaozhi`; retain it until replacement validation succeeds.
- Budget: capture actual replacement model bytes/runtime heap/CPU first; preserve the existing app/assets partitions and full alpha animation. Do not infer resource needs from an S3 model.

## Available acquisition routes

Espressif's [community TTS request issue](https://github.com/espressif/esp-sr/issues/88) accepts requests accompanied by an existing project link/overview, or sufficiently supported suggestions. It does not promise delivery of this phrase or the required9s variant. Its [customization process](https://docs.espressif.com/projects/esp-sr/en/latest/esp32/wake_word_engine/ESP_Wake_Words_Customization.html) also lists TTS and recorded-corpus routes; pricing requires vendor discussion. [Official ESP-SR](https://github.com/espressif/esp-sr) identifies9s as the C3-capable family.

No vendor message, public request, sample upload or purchase has been made. Continuous conversation API authorization does not authorize model-training procurement.

## Acceptance before installation

Require verified model files, compatible inference interface and a pinned source/build manifest. Measure initialization/reinitialization, heap/largest block and CPU with the existing animation. Test quiet/noisy near/far speech with recorded sample counts, false wakes during ordinary conversation and reply playback, repeated cancel/rearm, model failure fallback and unchanged manual controls. Do not replace local detection with continuous cloud audio upload.
