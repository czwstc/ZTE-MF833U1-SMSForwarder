import argparse
import json
import re
import os
import csv
from datetime import datetime
import requests

from urllib.parse import urlparse
import time

def fetch(url, headers=None):
    # If the user supplied a plain IP (no scheme and no path/query),
    # build the exact request URL shown in the curl example.
    parsed = urlparse(url)
    if not parsed.scheme:
        # assume it's just an IP
        url = "http://" + url
    # if the url has no path or parameters, append the fixed query
    parsed = urlparse(url)
    if not parsed.path or parsed.path == "/":
        # generate a timestamp parameter similar to curl's _=...
        ts = int(time.time() * 1000)
        url = f"{parsed.scheme}://{parsed.netloc}/goform/goform_get_cmd_process?isTest=false&cmd=sms_data_total&page=0&data_per_page=500&mem_store=1&tags=10&order_by=order+by+id+desc&_={ts}"
    # default headers exactly as in the curl command
    headers = headers or {
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Connection": "keep-alive",
        "DNT": "1",
        "Referer": f"{parsed.scheme}://{parsed.netloc}/index.html",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
    }
    r = requests.get(url, headers=headers, verify=False, timeout=10)
    r.raise_for_status()
    return r.json()

def is_valid_decoded(s: str) -> bool:
    s = s.strip()
    if len(s) < 2:
        return False
    if re.search(r'[\u4e00-\u9fff]', s):  # contains Chinese characters
        return True
    # common Chinese keywords: 验证码 (verification code), 您的 (your)
    if '\u9a8c\u8bc1\u7801' in s or '\u60a8\u7684' in s or '【' in s:
        return True
    printable = sum(1 for c in s if 32 <= ord(c) <= 126)
    return printable / max(1, len(s)) > 0.6 and len(s) >= 4

def decode_hex(hexstr: str) -> str:
    try:
        b = bytes.fromhex(hexstr)
    except Exception:
        return hexstr
    # try different offsets when decoding with utf-16-be (common for UCS2 output)
    for start in range(0, min(16, len(b))):
        try:
            s = b[start:].decode('utf-16-be')
        except Exception:
            continue
        if is_valid_decoded(s):
            return s.strip()
    # fall back to utf-8 / latin1
    try:
        s = b.decode('utf-8', errors='replace')
        if is_valid_decoded(s):
            return s.strip()
    except Exception:
        pass
    try:
        return b.decode('latin-1', errors='replace').strip()
    except Exception:
        return hexstr

def parse_date(d: str) -> str:
    # original format example: "26,03,03,13,43,16,+32"
    parts = d.split(',')
    if len(parts) >= 6:
        yy, mm, dd, hh, mi, ss = parts[:6]
        year = int(yy)
        year += 2000 if year < 100 else 0
        try:
            dt = datetime(year, int(mm), int(dd), int(hh), int(mi), int(ss))
            return dt.strftime("%Y/%m/%d %H:%M:%S")
        except Exception:
            pass
    return d

def format_row(msg: dict) -> tuple:
    number = msg.get("number", "")
    raw = msg.get("content", "")
    content = decode_hex(raw)
    date = parse_date(msg.get("date", ""))
    tag = msg.get("tag", "")
    # tag '2' indicates a message sent from the device; other tags (0) are received
    direction = "sent" if tag == "2" else "received"
    return number, content, date, direction

def load_config(path: str) -> dict:
    cfg = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    cfg[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    return cfg


def save_config(path: str, cfg: dict):
    with open(path, "w", encoding="utf-8") as f:
        for k, v in cfg.items():
            f.write(f"{k}={v}\n")


def send_bark(token: str, title: str, body: str):
    url = f"https://api.day.app/{token}/{requests.utils.quote(title)}/{requests.utils.quote(body)}"
    try:
        requests.get(url, timeout=5)
    except Exception:
        pass


def send_telegram(token: str, chatid: str, text: str):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chatid, "text": text}
    try:
        requests.post(url, data=payload, timeout=5)
    except Exception:
        pass


def main():
    p = argparse.ArgumentParser()
    # take an IP address as parameter; use it directly as the request URL
    p.add_argument("--ip", help="IP address or full URL to fetch data from (overrides config)", required=False)
    p.add_argument("--file", help="Use local JSON file instead of URL", required=False)
    p.add_argument("--bark", help="Bark device token", required=False)
    p.add_argument("--tg", help="Telegram bot token", required=False)
    p.add_argument("--mode", help="Notification mode (bark/tg/none)", required=False)
    p.add_argument("-c", "--config", help="Configuration file path", required=False)
    args = p.parse_args()

    # load or update config
    # default paths relative to script location
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = args.config or os.path.join(base_dir, "config.txt")
    cfg = load_config(config_path)
    if args.bark:
        cfg["bark"] = args.bark
    if args.tg:
        cfg["tg"] = args.tg
    if args.mode:
        cfg["mode"] = args.mode
    if args.ip:
        cfg["ip"] = args.ip
    if args.bark or args.tg or args.mode or args.ip:
        save_config(config_path, cfg)

    # fetch data
    # determine data source: file or ip (possibly from config)
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        ip_to_use = args.ip or cfg.get("ip")
        if not ip_to_use:
            print("Provide --ip or --file (or set ip in config)")
            return
        try:
            data = fetch(ip_to_use)
        except Exception as exc:
            print(f"Error fetching from {ip_to_use}: {exc}")
            return

    msgs = data.get("messages", [])

    # prepare notification settings
    bark_token = cfg.get("bark")
    tg_token = cfg.get("tg")
    chat_id = cfg.get("chatid")
    mode = cfg.get("mode", "")

    # load seen ids from database (stored next to script)
    seen = set()
    dbfile = os.path.join(base_dir, "db.csv")
    try:
        with open(dbfile, newline="", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                seen.add(row.get("id"))
    except FileNotFoundError:
        pass

    new_msgs = []
    for m in msgs:
        if m.get("id") not in seen:
            new_msgs.append(m)

    # print header and each message
    print("{:<22}  {:<80}  {:<8}  {}".format("Number", "Content", "Dir", "Time"))
    print("-"*140)
    for m in msgs:
        num, content, date, direction = format_row(m)
        print("{:<22}  {:<80}  {:<8}  {}".format(num[:22], content[:80], direction, date))

    # append new messages to database and send notifications
    if new_msgs:
        fieldnames = ["id", "number", "content", "date", "dir"]
        write_header = not os.path.exists(dbfile)
        with open(dbfile, "a", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            if write_header:
                writer.writeheader()
            for m in new_msgs:
                num, content, date, direction = format_row(m)
                writer.writerow({"id": m.get("id"),
                                 "number": num,
                                 "content": content,
                                 "date": date,
                                 "dir": direction})
                # notification text
                text = f"[{direction}] {num}: {content}"
                if (mode == "bark" or mode == "both") and bark_token:
                    send_bark(bark_token, "New SMS", text)
                if (mode == "tg" or mode == "both") and tg_token and chat_id:
                    send_telegram(tg_token, chat_id, text)

if __name__ == "__main__":
    main()