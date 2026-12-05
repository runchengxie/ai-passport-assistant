# 设备备份、受保护安装与恢复

[English](recovery.md)

固件安装目前是**手动开发者流程**，尚无完整的一键安装器或公开的设备专用批准清单。必须使用自己的 AI Passport ESP32-C3／8MiB 设备、已验证备份和已审查构建。现有流程只验证过未启用 Secure Boot 和 Flash 加密的情况，安全状态未知或不同的设备不要直接继续。下面命令仅用于读取和校验，不代表授予写入批准。

## 创建自己的可信备份

在独立环境中使用已测试的 `esptool==5.7.0`。将 `PASSPORT_PORT` 设为实际串口，并选择新的私有备份目录。先关闭其他串口监视程序；串口操作可能使设备复位。

```sh
python -m pip install esptool==5.7.0
export PASSPORT_PORT="/dev/ttyACM0"  # 按实际情况替换
export PASSPORT_BACKUP_DIR="$DATA_ROOT/ai-passport/backups/my-device-before-install"
(
set -e
umask 077
mkdir -p "$DATA_ROOT/ai-passport/backups"
mkdir -m 700 "$PASSPORT_BACKUP_DIR"  # 已存在时改用其他名称
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset read-mac
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset flash-id
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset get-security-info
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset read-flash 0x0 0x800000 "$PASSPORT_BACKUP_DIR/flash-full.bin"
python -m esptool --chip esp32c3 --port "$PASSPORT_PORT" --after no-reset verify-flash 0x0 "$PASSPORT_BACKUP_DIR/flash-full.bin"
chmod 600 "$PASSPORT_BACKUP_DIR/flash-full.bin"
sha256sum "$PASSPORT_BACKUP_DIR/flash-full.bin"
)
```

从实际输出确认 ESP32-C3、8MiB Flash、目标设备 MAC，以及安全功能未启用。读取和验证之间保持下载模式，不要启动可能改写保存状态的应用；验证并记录备份信息后再重启。

私下记录备份路径、准确的8,388,608字节长度、SHA256、目标 MAC 和校验结果。预期摘要应独立保存，不要从可能已变化的镜像重新生成所谓预期值。完整镜像包含身份和设置，不可公开，也不可使用另一台设备的备份。

## 准备自己的发布批准

使用干净、已审查的源码提交和[素材／构建流程](companion-ui.zh-CN.md)，构建前独立记录40位提交号。`tools/build_firmware.py` 只创建外部构建快照，**不会**生成批准清单或写入设备。

针对这次确切构建，检查 `build/flasher_args.json`，创建私有 JSON 清单，包含：

- `board`：`ai-passport-local`。
- `source_revision`：独立记录的40位提交号。
- `segments`：以各十六进制偏移（`0x0`、`0x8000`、`0x10000`、`0x360000`，以及可选且明确批准的 `0x9000`）为键，值为该分段的整数 `size` 和完整小写 SHA256 `sha256`。

`FlashPlan.from_flash_args(path, "esp32c3", 0x800000)` 可读取各分段的 `offset`、`size`、`digest`。调用 `validate()` 拒绝文件变化、重叠、范围越界和身份区擦除。独立保存清单 SHA256 与源码提交号作为已审查批准；下载或刚被修改的清单不能自动成为可信依据。

写入前再次观察当前设备芯片、Flash 容量与 MAC，使用独立记录的批准值调用 `bind_release(manifest_path, expected_digest, expected_revision, expected_mac, observed_mac)`，再调用 `write_arguments()`。它仅返回参数；操作者自己的串口写入流程必须使用同一台已观察设备，校验每个写入分段，并在之后对比身份字节。这里刻意不提供盲目全片擦除或绕过保护的安装命令。

分段安装擦除的所有扇区都必须避开 `0x356000..0x359fff`。保护程序会检查确切的身份保留分区表和分段边界。除非明确打算替换设置，否则保留 NVS；已配置设备不必写入可选的 NVS 分段。本地固件禁用了厂商 OTA／全片擦除。

## 恢复同一台设备

先备份当前状态。`tools.restore_image.restore_arguments(image, expected_digest, expected_mac, observed_mac)` 会先拒绝 MAC 不符、非8MiB镜像或摘要不符，再返回从 `0x0` 写入全镜像的参数。全量恢复会有意恢复同一设备的身份和保存状态，回退之后的 Wi-Fi／后端配置。分区表变化后，仅恢复旧应用可能不足。

备份摘要／读回校验成功，**不等于**已经做过实机恢复演练。本项目记录中的原设备恢复演练仍未执行。
