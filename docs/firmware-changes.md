# Firmware provenance and local changes

The firmware directory imports FoloToy/folo-ai-passport-xiaozhi at 3ecff6fe829e33d9e98a6f4bcf8eab1ffa7002ba. Its MIT license and notices are retained. Compare that revision when reviewing imported code; it was not all newly authored here.

Local changes are conditional on `CONFIG_LOCAL_VOICE_TERMINAL`, except dependency/test applicability updates:

- `main/boards/folotoy/ai-passport/config.json`: uniquely named ai-passport-local variant, 8 MiB factory partition layout, no local wake/AEC requirement, multiline display.
- `main/local_terminal/`: runtime English/Chinese catalogs and settings, temporary hotspot-only backend setup server with request nonce/Host/Origin checks. No OpenAI key on device.
- `main/application.cc`: bypass vendor activation/OTA, force configured WebSocket, reject remote task/system commands, omit transcript logs.
- `main/protocols/websocket_protocol.cc`: no MCP advertisement in local mode.
- `main/boards/common/wifi_board.cc`: local AP name and temporary setup service; no OTA configuration field.
- `main/boards/folotoy/ai-passport/ai_passport_board.cc`: click-to-record/submit/cancel, long-OK settings; unchanged physical pins.
- `main/idf_component.yml`: esp-ml307 3.7.6 pulls uart-uhci 0.4.1 with IDF 6.1 GDMA compatibility; remove unused conflicting uart-eth-modem dependency.
- `scripts/tests/`: explicitly scope absent multi-board fixtures and test actual Passport variant/target behavior. See vendor-tests.md.

Factory-only layout preserves cardid at 0x356000. Builds occur in generated snapshots under the data root; no generated source/build compatibility symlinks are created. Initial runtime transport is LAN WS; remote TLS operation and live OpenAI adapters are not implemented yet.
