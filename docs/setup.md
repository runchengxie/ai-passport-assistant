# Setup

[简体中文](setup.zh-CN.md)

Use Python 3.12 or newer and install the project with `python -m pip install '.[test]'` in a dedicated environment outside the source checkout. Run `python -m pytest` for backend tests. libopus and ffmpeg are needed for audio tests.

Store private configuration under CONFIG_ROOT/projects/ai-passport-assistant and runtime/build output under DATA_ROOT/ai-passport. Configured roots must be explicitly passed to tools. Do not commit tokens, Wi-Fi passwords, firmware dumps or recordings.
