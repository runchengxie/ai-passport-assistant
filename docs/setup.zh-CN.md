# 配置

[English](setup.md)

需要 Python3.12 或更新版本、libopus 和 ffmpeg。以下命令在仓库根目录执行。固件安装属于单独的[手动开发者流程](recovery.zh-CN.md)，这些后端配置步骤不会写入设备。

## 准备后端

保留已有的目录配置，或自行选择绝对路径。例如：

```sh
export CONFIG_ROOT="${CONFIG_ROOT:-${XDG_CONFIG_HOME:-$HOME/.config}}"
export DATA_ROOT="${DATA_ROOT:-$HOME/.local/share}"
mkdir -p "$DATA_ROOT/ai-passport/runtime" "$DATA_ROOT/ai-passport/fixtures" "$CONFIG_ROOT/projects/ai-passport-assistant"
chmod 700 "$CONFIG_ROOT/projects/ai-passport-assistant"
python3 -m venv "$DATA_ROOT/ai-passport/runtime/backend-venv"
. "$DATA_ROOT/ai-passport/runtime/backend-venv/bin/activate"
python -m pip install '.[test]'
python -m pytest
```

**启动后端之前**先生成离线语音文件。源码中包含已署名的上游提示音：

```sh
ffmpeg -i firmware/main/assets/locales/zh-CN/welcome.ogg -ar 16000 -ac 1 -f s16le "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

英文提示音将 `zh-CN` 换成 `en-US`。这是预录音硬件测试，不会调用模型。

## 私有服务配置

[配置模板](../config.example.toml)默认绑定回环地址，供本机测试。连接局域网设备时，请将下例地址替换成电脑实际的私有 IPv4。命令会创建私有配置和随机设备令牌，不打印令牌，也不会覆盖已有文件：

```sh
export PASSPORT_BIND_IP="192.168.1.50"  # 替换成电脑的私有 IPv4
python - <<'PY'
import os, secrets
from pathlib import Path
source = Path('config.example.toml').read_text()
source = source.replace('host = "127.0.0.1"', 'host = "' + os.environ['PASSPORT_BIND_IP'] + '"')
source = source.replace('REPLACE_WITH_A_RANDOM_DEVICE_TOKEN', secrets.token_urlsafe(32))
path = Path(os.environ['CONFIG_ROOT']) / 'projects/ai-passport-assistant/server.toml'
with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as stream:
    stream.write(source)
PY
```

个人配置、Wi-Fi 密码、令牌、备份和录音应保存在仓库外。设备令牌与 OpenAI API Key 相互独立。

启动后端：

```sh
python -m passport_assistant --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml" --audio "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

## 连接设备

独立完成受保护的固件安装流程后，手机连接 `Passport-*` 热点。如果尚未预置后端配置，先打开 `http://192.168.4.1:8080`，填写完整后端地址和私有 `server.toml` 中的设备令牌并保存：

```text
ws://192.168.1.50:18791/xiaozhi/v1/
```

IPv4 替换成上面配置的地址，必须保留 `/xiaozhi/v1/` 路径和结尾斜杠。随后打开 `http://192.168.4.1` 配置 Wi-Fi；务必先保存后端设置，再让 Wi-Fi 配网退出。两个设备页面都不需要 OpenAI API Key。初始连接是面向可信局域网的带认证明文 WebSocket，不应直接暴露到互联网；WSS 证书配置属于单独的远程使用工作。

按 OK 开始录音，再按 OK 提交；播报时按 OK 取消。UP/DOWN 调音量，待机时长按 OK 进入设置。UP/DOWN 选择，OK 应用语言、配网或返回。界面语言不改变麦克风数据和协议标识。付费问答、搜索和 GPT-Live 播报需按各自指南单独开启。
