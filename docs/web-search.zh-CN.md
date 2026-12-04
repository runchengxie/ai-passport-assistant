# 按需联网搜索

[English](web-search.md)

可以直接问需要最新资料的问题，或说“搜一下……”。语音模型会按需调用一次只读网页搜索，再简短播报答案并提到来源。普通聊天跳过搜索。查天气需要说明城市；设备不会提供定位。查询也可能失败或出现错误，需要准确性时请核对来源。

语音模型和 Sage 音色保持不变。搜索使用 `gpt-5.4-mini` 的 Responses API `web_search` 工具，沿用电脑上的私有 OpenAI 密钥。只有发起搜索时才增加相应模型和搜索费用。没有后台搜索、自动重试、账号操作、购买或任意网址抓取能力。

## 开启与关闭

在现有[持续语音后端命令](openai-live.zh-CN.md)后添加：

```sh
--web-search --search-report "$DATA_ROOT/ai-passport/runtime/web-search/latest-sources.html"
```

先创建私有的报告父目录，再启动服务。继续按原有方式向服务传入必要的代理环境变量。项目已声明新的 `httpx[socks]` 依赖，重启前需在后端环境中安装项目。不加 `--web-search` 即恢复无搜索的语音问答；离线和单次测试模式不能开启搜索。无需刷固件。

来源报告包含最近一次**成功搜索**的可点击 HTTPS 标题、链接和查询时间，不保存问题、答案、录音或密钥。请在电脑上打开这份私有 HTML 文件；设备屏幕不能点击链接。查询失败时会保留上次成功的报告，请注意时间。标题和网址可能透露查询主题；报告仅保存在本机，没有公开网页服务。

搜索限制为 20 秒、400 字符查询、256 KiB 响应、6,000 字符参考资料和五个来源链接。每次按键提交最多产生两个 Realtime 响应，每个限制 512 token 和 12 秒生成语音；此外最多一次搜索请求，限制 1,000 输出 token 和一次托管工具调用。“我查一下”等前置语音会被丢弃，只向设备播放最长 12 秒的最终答案。外部处理仍受整轮 60 秒时限约束。工具参数、返回资料和服务错误均会校验或限长；取消会关闭传输。搜索失败会明确返回不可用，语音指令要求如实说明，不能编造实时结果。

问题和语音会发送给 OpenAI 处理。本地日志只记录脱敏状态、来源数量和 Realtime token 总数（不含额外搜索用量）。搜索设置 `store: false`，本地不保留录音或转录；每次问答仍相互独立。

官方参考：[Realtime 工具调用](https://developers.openai.com/api/docs/guides/realtime-conversations#function-calling)、[网页搜索与来源](https://developers.openai.com/api/docs/guides/tools-web-search)、[搜索模型能力](https://developers.openai.com/api/docs/models/gpt-5.4-mini)。
