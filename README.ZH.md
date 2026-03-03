[English version](README.md)

# ZTE MF833U1 短信转发器

本项目用于与attached在路由器上作为备用WAN的ZTE MF833U1 USB dongle配合使用。
该调制解调器能够接收短信，这个脚本会定期轮询设备以获取任何新消息。

Python工具脚本（`getsms.py`）定期运行（例如通过cron每分钟运行一次），将接收到的短信转发到
通知服务，例如 **Bark** 或 **Telegram**。Bark是一个推送通知工具（https://bark.day.app/#/en-us/），
可以直接将警报推送到你的设备上。消息同时记录到本地CSV数据库中，
避免重复发送。

![设备设置](pic/pic1.jpg)

## 功能

- 轮询 MF833U1 HTTP API 并解码短信内容
- 区分发送和接收的消息
- 将配置令牌（Bark、Telegram、IP地址）存储在 `config.txt` 中，并附带模板 `config.example`
- 将消息历史保存到同一目录中的 `db.csv`
- 支持CLI参数进行一次性运行和配置更新

## 使用方法

1. 将 `config.example` 复制到 `config.txt` 并填入你的调制解调器IP和通知令牌。
2. 手动运行或添加到cron任务：

   ```sh
   cd /path/to/InternalSMS
   python getsms.py -c config.txt
   ```

3. 根据你希望如何接收警报调整 `--mode` 为 `bark`、`tg`、`both` 或 `none`。

## 依赖

- Python 3
- `requests` 库

如需安装，可通过pip安装：

```sh
pip install requests
```

## 配置文件示例

```ini
# 调制解调器的IP地址或完整URL
ip=192.168.0.1

# 通知设置
bark=你的_BARK_设备令牌
tg=你的_TELEGRAM_BOT令牌
chatid=你的_CHAT_ID

# 通知模式："bark"、"tg"、"both" 或 "none"
mode=both
```

---

本项目包含英文版本的README，详见 `README.md`。
