# 连续对话与语音备忘

[English](companion.md)

可选模式在设备本次连接内保留最近三轮完整问答，十分钟后过期；断线后重新开始。普通对话和原始录音不写入磁盘。每次提交录音先增加一次付费 `gpt-4o-mini-transcribe` 转写，再交给 Realtime 回答和 GPT-Live 发声，不自动重试。

在 Git 外建立私有数据目录，权限设为 `0700`，给[现有新音色启动命令](gpt-live-voice.zh-CN.md)增加 `--companion-directory "$DATA_ROOT/ai-passport/companion"`。必须同时启用 `--gpt-live-voice-selection`。独立数据库权限为 `0600`；需要长期保留时单独备份，它不在设备 Flash 备份中。

| 说法 | 行为 |
| --- | --- |
| “记住，我喜欢简短的回答” | 保存明确记忆，后续回答作为背景参考 |
| “帮我记一下，周末去看海” | 保存一条备忘 |
| “查看记忆”／“查看备忘” | 播报数量与最近一条 |
| “删除记录12” | 删除对应记忆或备忘，并清除当前短期对话 |
| “清空记忆”／“清空备忘” | 删除该类全部记录，并清除当前短期对话 |
| “开始新对话” | 仅清除短期对话 |

命令按整句开头明确匹配，不由模型推断。转写可能听错，请核对屏幕文字。删除仍需语音转写，但不需要推理调用。保存和删除发生在播报确认之前，因此取消播报不会撤销操作。最多50条记忆、200条备忘，每条1000字。普通提问仅携带明确保存的记忆，备忘不会自动发给回答模型。

在电脑本地搜索／查看备忘；将输出重定向到 Git 外的私有文件可导出 JSON：

```sh
python -m passport_assistant.companion --directory "$DATA_ROOT/ai-passport/companion" --kind note --search 看海
```

这些输出包含私有内容，不要放入 Issue、日志或演示截图。本服务使用现有令牌识别单个可信用户，不是多用户系统。

## 脱离日常电脑运行

后端可运行在常开的 Linux 主机上，需要 Python 3.12+、ffmpeg、libopus，以及可靠的 OpenAI HTTPS／WebSocket 出站连接。按 `pyproject.toml` 安装依赖，另行配置密钥，使用稳定发布目录，不使用临时工作树。启动同一条已验证命令，绑定新主机内网地址，修改设备后端地址；确认录音、搜索、播放、取消都正常后，再停止原主机。

可使用 [systemd 用户服务模板](../deploy/ai-passport-assistant.service.example)，替换全部占位路径后安装到 `~/.config/systemd/user/ai-passport-assistant.service`，再运行 `systemctl --user daemon-reload` 和 `systemctl --user enable --now ai-passport-assistant`。用 `loginctl show-user "$USER" -p Linger` 检查无人登录运行条件；未启用时需要单独的本地管理步骤。

systemd 用户服务可使用完整的 `ExecStart`、`UMask=0077`、`Restart=on-failure`、稳定的 `WorkingDirectory` 和 `PYTHONPATH`，所需代理变量私下配置。服务重启不会重放问题。退出登录／重启后是否自动运行取决于用户服务和 linger 配置，临时服务不代表已设置开机启动。当前明文内网 WebSocket 不应直接映射到公网；远程部署先配置可信 TLS 端点和设备证书验证。本功能没有创建远程主机。

鲸鱼娘现有界面已支持聆听、思考、说话和出错状态动画；本次不增加全双工、唤醒词或新素材。
