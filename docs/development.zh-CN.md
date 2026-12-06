# 开发指南

[English](development.md)

按工作所在层选择工具：设备使用 C++ 和 ESP-IDF 的 C 驱动；电脑后端继续使用 Python；公开静态 Demo 使用 Astro 与 TypeScript。目前没有实测瓶颈支持把整个后端改写为 C++。

## 电脑后端

使用 Python3.12+，安装 `.[test]`，然后运行：

```sh
python -m pytest
python -m unittest discover -s firmware/scripts/tests -v
```

音频依赖和私有服务配置见[配置指南](setup.zh-CN.md)。生成的音频、构建、日志和备份放在配置的数据目录，凭据放在私有配置根目录。

## 设备固件

使用 ESP-IDF6.1.1 和标准 AI Passport 板级构建器。版本选择及资源说明见[独立固件](standalone-firmware.zh-CN.md)、[USB 通道](usb-transport.zh-CN.md)和[性能分析](performance-analysis.zh-CN.md)。写入前先阅读[恢复指南](recovery.zh-CN.md)。编译或电脑模拟通过，不等于实机验收。

## 静态 Demo

源码在 `site/`，依赖固定在 `site/package-lock.json`。需要 Node24 和 ffmpeg。构建器创建新的外部快照，把依赖、海报、缓存和输出留在源码之外：

```sh
python tools/build_site.py \
  --work-dir "$DATA_ROOT/ai-passport/experiments/my-demo-build" \
  --output-dir "$DATA_ROOT/ai-passport/experiments/my-demo-output"
```

使用尚不存在的目录，已有产物不会覆盖。构建器检查公开素材的固定 Git 摘要，导出透明静态海报，然后运行 TypeScript 检查、状态／偏好测试及 Astro 构建。只发布输出目录；网页不包含模型连接或凭据。

Pages 工作流构建 PR，并通过已有 `github-pages` 环境发布已审查的 `main` 推送。站点位于 `/ai-passport-deepseek-maid/`，合并前需验证带基础路径的素材。遵守[美术署名说明](../site/public/ARTWORK.txt)中的非商业及相同方式共享要求。
