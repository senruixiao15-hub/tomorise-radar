"""Validate a reviewed dashboard report and optionally send it to DingTalk."""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, quote_plus, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")


def previous_week(today: date) -> tuple[date, date]:
    monday = today - timedelta(days=today.weekday())
    sunday = monday - timedelta(days=1)
    return sunday - timedelta(days=6), sunday


def load_report(root: Path, today: date) -> tuple[str, str, date, date]:
    start, end = previous_week(today)
    filename = f"tomorise-竞品周报-{start}_{end}.md"
    archive_path = root / "report_archive.json"
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    report = archive.get(filename)
    if not report:
        report_path = root / "reports" / filename
        if report_path.exists():
            report = report_path.read_text(encoding="utf-8")
    if not report:
        raise RuntimeError(f"未找到完整自然周报告：{filename}；不发送钉钉消息")
    return filename, report.strip(), start, end


def validate_report(root: Path, report: str, start: date, end: date) -> None:
    import sys
    sys.path.insert(0, str(root))
    import radar_core as core
    from radar_store import read_dataset

    data = read_dataset(root)
    if date.fromisoformat(data["meta"]["cutoff"]) < end:
        raise RuntimeError("数据观测截止早于报告周末；请先完成本周数据核查")
    expected_period = f"{start:%Y.%m.%d}–{end:%m.%d}"
    if expected_period not in report or "Asia/Shanghai" not in report:
        raise RuntimeError("报告内统计周期或时区与本次任务不一致")
    for heading in ("**📌 本周核心发现**", "**🤝 达人合作**", "**📱 官号动态**", "**💡 TomoRise可以测试什么**"):
        if report.count(heading) != 1:
            raise RuntimeError("报告缺少四模块模板或模块重复")
    image_name = f"tomorise-weekly-overview-{start}_{end}.png"
    image_url = f"https://raw.githubusercontent.com/senruixiao15-hub/tomorise-radar/main/{image_name}"
    if not report.startswith("![") or image_url not in report.splitlines()[0] or not (root / image_name).is_file():
        raise RuntimeError("周报首图缺失或不是本次自然周的概览图")
    valid_posts = {p["url"] for p in core.within(core.normalized(data), start, end)}
    references = re.findall(r"\[查看原帖\]\((https://[^)]+)\)", report)
    if len(references) != len(set(references)) or any(url not in valid_posts for url in references):
        raise RuntimeError("原帖引用重复、未入库或不在当前自然周")
    if re.search(r"^\s*\|", report, flags=re.MULTILINE):
        raise RuntimeError("钉钉报告正文不能包含宽表格")
    if len(report.encode("utf-8")) > 18000:
        raise RuntimeError("报告超过手机端消息长度预算")


def ding_url(webhook: str, secret: str) -> str:
    parsed = urlsplit(webhook)
    query = dict(parse_qsl(parsed.query))
    if (parsed.scheme != "https" or parsed.netloc != "oapi.dingtalk.com"
            or parsed.path != "/robot/send" or not query.get("access_token")
            or set(query) != {"access_token"} or parsed.fragment):
        raise RuntimeError("DING_WEBHOOK_3 必须是钉钉机器人的原始 HTTPS Webhook 地址")
    timestamp = str(int(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    digest = hmac.new(secret.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha256).digest()
    sign = quote_plus(base64.b64encode(digest).decode("utf-8"))
    separator = "&" if "?" in webhook else "?"
    return f"{webhook}{separator}timestamp={timestamp}&sign={sign}"


def send_markdown(webhook: str, secret: str, text: str, title: str = "🌱 TomoRise｜竞品周报") -> None:
    payload = {
        "msgtype": "markdown",
        "markdown": {"title": title, "text": text},
        "at": {"isAtAll": False},
    }
    request = Request(
        ding_url(webhook, secret),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except Exception:
        raise RuntimeError("钉钉请求未得到可确认的成功结果；请核对群消息后再决定是否重发") from None
    if result.get("errcode") != 0:
        raise RuntimeError(f"钉钉返回失败：errcode={result.get('errcode')}；请检查签名、机器人状态和安全设置")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--today", help="测试用日期，格式 YYYY-MM-DD")
    parser.add_argument("--preview", required=True)
    parser.add_argument("--send", action="store_true")
    parser.add_argument("--check-config", action="store_true", help="Validate credentials locally; do not contact DingTalk")
    parser.add_argument("--state", default=".delivery-state/sent.json")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    today = date.fromisoformat(args.today) if args.today else datetime.now(TZ).date()
    filename, report, start, end = load_report(root, today)
    validate_report(root, report, start, end)
    Path(args.preview).write_text(report + "\n", encoding="utf-8")

    webhook = os.environ.get("DING_WEBHOOK_3", "").strip()
    secret = os.environ.get("DING_SECRET_3", "").strip()
    if args.send or args.check_config:
        if not webhook or not secret:
            raise RuntimeError("缺少 GitHub Actions secrets：DING_WEBHOOK_3 / DING_SECRET_3；不发送钉钉消息")
        ding_url(webhook, secret)
        print("configuration_present: webhook format valid; signing key present (no network verification)")

    if not args.send:
        print(f"preview_only: {filename} ({start}–{end})")
        return
    state_path = Path(args.state)
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    delivery_key = f"{start}_{end}"
    if delivery_key in state:
        print(f"already_sent: {filename}")
        return
    send_markdown(webhook, secret, report)
    state[delivery_key] = {"filename": filename, "sent_at": datetime.now(TZ).isoformat()}
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"sent: {filename} ({start}–{end})")


if __name__ == "__main__":
    main()
