# 项目名称与兼容性

[English](project-identity.md)

项目命名为 **AI Passport DeepSeek Maid**，中文展示名为 **AI Passport 鲸鱼娘**。正式仓库为 [runchengxie/ai-passport-deepseek-maid](https://github.com/runchengxie/ai-passport-deepseek-maid)。名称表示鲸鱼娘角色主题，不会改变已配置的推理或语音服务。

已安装环境保留以下标识，以兼容现有使用方式：

| 标识 | 保留值 |
| --- | --- |
| Python 发行包 | `ai-passport-assistant` |
| Python 模块／后端命令 | `passport_assistant`／`python -m passport_assistant` |
| 已有服务／服务模板 | `ai-passport-assistant.service` |
| 个人配置分组 | `CONFIG_ROOT/projects/ai-passport-assistant` |
| 设备备份与数据归属 | `DATA_ROOT/ai-passport` |
| 板型／分区／协议 | 原有标识及持久化设置 |

仓库改名不需要搬动凭据、覆盖 NVS、重装固件或迁移备忘数据库。历史提交编号、许可声明及部署记录继续保留。新检出可用新仓库名；已有检出先核对仓库所有者和远程配置，再更新拉取／推送地址：

```sh
git remote set-url origin https://github.com/runchengxie/ai-passport-deepseek-maid.git
git remote -v
```

改用 DeepSeek 模型，以及定制“哈喽肥鱼”唤醒模型，均属于后续独立改动。取得并验证兼容模型之前，本地唤醒模型仍为 `wn9s_nihaoxiaozhi`。
