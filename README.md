# AI Passport DeepSeek Maid

[简体中文](README.zh-CN.md)

A small whale-themed voice companion for the **FoloToy AI Passport**. Press a button—or use the supported wake word—say something, and hear a reply while your whale companion reacts on screen.

The badge handles listening, playback and animation. A computer runs the backend and connects to your chosen AI service. “DeepSeek Maid” is the character theme; the conversation model is configurable.

**[Try the web demo](https://runchengxie.github.io/ai-passport-deepseek-maid/)** · **[Setup guide](docs/setup.md)** · **[Documentation](docs/README.md)**

## What can it do?

- Talk using buttons or local voice wake, with optional automatic submission.
- Show the whale companion's expressions during a conversation.
- Use optional web search, conversation context and explicit voice notes.
- Connect over Wi-Fi, or try the separate USB desktop firmware.

## Where should I start?

| Your situation | Next step |
|---|---|
| Just curious | [Open the demo](https://runchengxie.github.io/ai-passport-deepseek-maid/)—no device or account needed. |
| Already have an AI Passport | Follow [setup](docs/setup.md). Start with the fixed-reply offline test. |
| Want to change the project | See [development](docs/development.md) and the [documentation index](docs/README.md). |

For a real device, you need an AI Passport, a computer and a USB cable. Live conversations also need your own configured model service; its usage fees apply. The browser demo and offline playback test make no model calls.

Firmware installation is still a manual developer process. **[Back up your badge first](docs/recovery.md)** before flashing.

## Current progress

Wi-Fi live conversation and USB fixed replies have passed hands-on checks, including the 60-second recording limit and retry. USB long replies and interruption also passed. This is an experimental project: an unexpected restart during backend reconnection is under investigation; battery life, extended endurance and the custom “你好肥鱼” wake model need more work. See the [test records and limitations](docs/validation-status.md).

Code is [MIT licensed](LICENSE). Whale artwork follows **CC BY-NC-SA 4.0**; see [licensing and attribution](docs/licensing.md).
