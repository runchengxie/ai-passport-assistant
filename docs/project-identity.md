# Project identity and compatibility

[简体中文](project-identity.zh-CN.md)

The project is named **AI Passport DeepSeek Maid**, with the Chinese display name **AI Passport 鲸鱼娘**. Its canonical repository is [runchengxie/ai-passport-deepseek-maid](https://github.com/runchengxie/ai-passport-deepseek-maid). The name describes the whale character theme; it does not change the configured reasoning or speech provider.

Existing installed identifiers remain compatible:

| Identifier | Retained value |
| --- | --- |
| Python distribution | `ai-passport-assistant` |
| Python module / backend command | `passport_assistant` / `python -m passport_assistant` |
| Existing service / template | `ai-passport-assistant.service` |
| Personal configuration grouping | `CONFIG_ROOT/projects/ai-passport-assistant` |
| Device backups and data owner | `DATA_ROOT/ai-passport` |
| Device board / partitions / protocol | Existing identifiers and persistent settings |

There is no need to move credentials, overwrite NVS, reinstall firmware or migrate a notes database because the repository was renamed. Preserve historical commit IDs, licensing notices and existing deployment records. New source checkouts may use the new repository name; update the fetch and push URL for an existing checkout after verifying its owner and remote:

```sh
git remote set-url origin https://github.com/runchengxie/ai-passport-deepseek-maid.git
git remote -v
```

Model migration to DeepSeek and a custom “哈喽肥鱼” wake model are separate changes. The current local wake model remains `wn9s_nihaoxiaozhi` until a compatible replacement has been obtained and verified.
