# Setup

[简体中文](setup.zh-CN.md)

Use Python3.12 or newer, libopus and ffmpeg. Run commands from the repository root. Firmware installation is a separate [manual developer workflow](recovery.md); these backend steps do not write the device.

## Prepare the backend

Keep existing configured roots, or choose your own absolute directories. For example:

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

Create the offline speech fixture **before** starting the backend. The attributed upstream prompt is included in the source tree:

```sh
ffmpeg -i firmware/main/assets/locales/en-US/welcome.ogg -ar 16000 -ac 1 -f s16le "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

For the Chinese prompt, replace `en-US` with `zh-CN`. This is a prerecorded hardware test; no model is called.

## Private server configuration

The [configuration template](../config.example.toml) defaults to loopback for local tests. For a badge on the LAN, replace the example below with the computer's actual private IPv4 address. This command creates a private configuration and random device token without printing it; it refuses to overwrite an existing file:

```sh
export PASSPORT_BIND_IP="192.168.1.50"  # replace with your computer's private IPv4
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

Keep personal configuration, Wi-Fi passwords, tokens, backups and recordings outside the repository. The device token is independent of the OpenAI API key.

Start the backend:

```sh
python -m passport_assistant --config "$CONFIG_ROOT/projects/ai-passport-assistant/server.toml" --audio "$DATA_ROOT/ai-passport/fixtures/welcome-16k.pcm"
```

## Connect the badge

After independently completing the guarded firmware workflow, connect the phone to `Passport-*`. If backend settings were not preprovisioned, first open `http://192.168.4.1:8080`, enter the full backend URL and the token from your private `server.toml`, and save them:

```text
ws://192.168.1.50:18791/xiaozhi/v1/
```

Replace the IPv4 with the address used above. The `/xiaozhi/v1/` path and trailing slash are required. Then open `http://192.168.4.1` to configure Wi-Fi; save backend settings before Wi-Fi exits setup mode. Neither device page needs the OpenAI API key. This initial connection is authenticated plaintext WebSocket for a trusted LAN; do not expose it directly to the internet. WSS certificate provisioning is a separate remote-operation task.

OK starts recording; OK again submits; OK during playback cancels. UP/DOWN adjust volume. Hold OK at idle for settings. UP/DOWN select and OK applies language, Wi-Fi setup or Back. UI language does not change microphone data or protocol identifiers. Paid Q&A, search and GPT-Live speech are separately opt-in through their linked guides.
