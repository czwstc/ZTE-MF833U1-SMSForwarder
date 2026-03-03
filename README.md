[中文版本](README.ZH.md)

# ZTE MF833U1 SmsForwarder

This project is designed to work with a ZTE MF833U1 USB dongle attached to a router as a backup WAN.
The modem is capable of receiving SMS messages, and this script periodically polls the device to fetch any new
messages.

A Python utility (`getsms.py`) runs (e.g. via cron, every minute) and forwards any freshly received SMS to
notification services such as **Bark** or **Telegram**. Bark is a push notification tool (https://bark.day.app/#/en-us/) that
can deliver alerts directly to your device. Messages are also logged into a local CSV database so
duplicates are not resent.

![Device Setup](pic/pic1.jpg)

## Features

- Polls the MF833U1 HTTP API and decodes SMS content
- Distinguishes between sent & received messages
- Stores configuration tokens (Bark, Telegram, IP address) in `config.txt` alongside a template
  `config.example`
- Saves message history to `db.csv` in the same directory
- Supports CLI arguments for one-off runs / configuration updates

## Usage

1. Copy `config.example` to `config.txt` and fill in your modem IP and notification tokens.
2. Run manually or add to cron:

   ```sh
   cd /path/to/InternalSMS
   python getsms.py -c config.txt
   ```

3. Adjust `--mode` to `bark`, `tg`, `both`, or `none` depending on how you want alerts sent.

## Dependencies

- Python 3
- `requests` library

Install via pip if necessary:

```sh
pip install requests
```

---

The repository includes a Chinese translation of this README in `README.ZH.md`.