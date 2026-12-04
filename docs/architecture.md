# Architecture

The ESP32-C3 captures mono audio and exchanges raw Opus frames and JSON state events over an authenticated WebSocket connection. A dedicated computer backend owns each connection's temporary audio and conversation state. Providers perform ASR, model inference and TTS; no external tools are available in version one. Audio buffers are bounded and cancellation tears down response tasks.
