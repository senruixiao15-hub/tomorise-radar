"""Prepare locally reviewed daily bulletins and verify them before delivery."""
import argparse
import hashlib
import json
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import urlopen

from radar_core import normalized
from radar_store import read_dataset
from tomorise_dingtalk_weekly import TZ, ding_url, send_markdown

TITLE = "🌎 TomoRise｜竞品日报"
DASHBOARD = "https://tomorise-radar.streamlit.app/"
RAW = "https://raw.githubusercontent.com/senruixiao15-hub/tomorise-radar/main/"
WEEK = "一二三四五六日"
PLATFORMS = ("Instagram", "Facebook", "TikTok", "YouTube")
HEADINGS = ["🤝 达人合作", "📱 官号动态", "📢 Meta 在投广告", "💡 今日洞察"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def group_by(items, field):
    groups = defaultdict(list)
    for item in items:
        groups[item[field]].append(item)
    return groups


def build_rows(brands, posts):
    creators = [item for item in posts if item["scope"] == "kol" and item["confirmed"]]
    official = [item for item in posts if item["scope"] == "organic"]
    rows = []

    def row(label, group, bold=False, persons=False):
        def count(items):
            if persons:
                return len({(item["platform"], item["account"].lower().lstrip("@")) for item in items})
            return len({item["key"] for item in items})
        rows.append((label, [count([item for item in group if item["brand"] == brand])
                             for brand in brands] + [count(group)], bold))

    row("合作达人", creators, True, True)
    row("达人帖", creators, True)
    for fmt in ("Story", "Reel"):
        row("IG " + fmt, [item for item in creators if item["platform"] == "Instagram" and item["format"] == fmt])
    extra = [item for item in creators if item["platform"] != "Instagram" or item["format"] not in ("Story", "Reel")]
    for platform, group in group_by(extra, "platform").items():
        row(platform + " 达人帖", group)
    row("官号发布", official, True)
    for platform in PLATFORMS:
        row(platform, [item for item in official if item["platform"] == platform])
    return rows


def draw_table(path, brands, rows):
    from PIL import Image, ImageDraw, ImageFont
    fonts = ["/System/Library/Fonts/Hiragino Sans GB.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "C:/Windows/Fonts/msyh.ttc"]
    font_path = next((font for font in fonts if Path(font).exists()), None)
    require(font_path, "需要中文字体")
    widths = [282] + [216] * len(brands) + [156]
    heights = [126] + [86] * len(rows)
    canvas = Image.new("RGB", (sum(widths), sum(heights)), "white")
    draw = ImageDraw.Draw(canvas)
    navy = "#142B45"
    table = [("已收录", brands + ["合计"], True)] + rows
    for index, (label, cells, bold) in enumerate(table):
        top = sum(heights[:index])
        for column, value in enumerate([label] + cells):
            left = sum(widths[:column])
            width, height = widths[column], heights[index]
            fill = navy if not index else "#EAF1F9" if bold else "white"
            draw.rectangle((left, top, left + width, top + height), fill=fill, outline="#CBD9E9", width=2)
            text = str(value or "—").replace("Varsity Tutors", "Varsity\nTutors")
            for size in range(37 if index else 34, 15, -1):
                font = ImageFont.truetype(font_path, size)
                bounds = draw.multiline_textbbox((0, 0), text, font=font, align="center")
                if bounds[2] - bounds[0] < width - 18:
                    break
            draw.multiline_text((left + (width-bounds[2]-bounds[0])/2, top + (height-bounds[3]-bounds[1])/2),
                                text, font=font, fill="white" if not index else navy,
                                align="center", stroke_width=int(bold or column == 0))
    canvas.save(path, optimize=True)


def clean(value):
    text = " ".join(str(value or "").split())
    require(not re.search(r"https?://|!\[|\]\(|@all", text, re.I), "文案中只能通过已核来源插入链接")
    return text.replace("[", "【").replace("]", "】")


def advertising(review, brands, day):
    ads = {}
    for ad in review.get("ads", []):
        ad_id = str(ad["id"])
        require(ad_id.isdigit() and ad["brand"] in brands, "广告 ID 或主体错误")
        require(ad["observed_for"] == str(day) and ad.get("verified") is True, "广告时段未复核")
        require(ad_id not in ads, "广告 ID 重复")
        ads[ad_id] = ad
    if not ads:
        return [clean(review.get("ad_note") or "昨日投放状态未核实，暂无可引用广告。")]
    lines = []
    stats = [f"昨日有投放记录的样本共 {len(ads)} 条"]
    for key, label in (("started", "新开"), ("ended", "结束")):
        known = sum(ad.get(key) == str(day) for ad in ads.values())
        if known or all(ad.get(key) for ad in ads.values()):
            stats.append(f"{label} {known} 条")
    lines.append("，".join(stats) + "。")
    for brand, records in group_by(ads.values(), "brand").items():
        lines.append(f"**{brand}｜{len(records)} 条**")
        for category, group in group_by(records, "category").items():
            sample = group[0]
            link = f"https://www.facebook.com/ads/library/?id={sample['id']}"
            lines.append(f"- **{clean(category)} · {len(group)} 条**　[{clean(sample['title'])}]({link})　{clean(sample['summary'])}")
    return lines


def render(data, day, review, picture):
    require(review["day"] == str(day) and review.get("reviewed") is True, "需要当天复核记录")
    require(date.fromisoformat(data["meta"]["cutoff"]) >= day, "数据快照过期")
    brands = [record["name"] for record in data["brands"]]
    records = normalized(data)
    posts = [item for item in records if item["date"] == day]
    require(all(item["brand"] in brands for item in posts), "存在未知品牌")
    rows = build_rows(brands, posts)
    official = [item for item in posts if item["scope"] == "organic"]
    creators = [item for item in posts if item["scope"] == "kol" and item["confirmed"]]
    backfill = set(review.get("backfill", []))
    extra = [item for item in records if item["key"] in backfill and item["date"] < day
             and (item["scope"] == "organic" or item["confirmed"])]
    require(len(extra) == len(backfill), "补录须为早于日报日的已核实原帖")
    intro = clean(review["summary"])
    require(intro, "缺少日报导语")
    lines = [f"### {TITLE}", f"{day:%Y.%m.%d} · 周{WEEK[day.weekday()]} · 北京时间",
             intro + f" 昨日收录 {len(official)} 条官号原帖、{len(creators)} 条已确认合作帖。",
             f"![已收录]({RAW}{picture})"]
    selected = set(review.get("featured", [item["key"] for item in creators + official]))
    require(selected <= {item["key"] for item in creators + official}, "精选原帖不属于当天或未确认")
    for section, group, scope in zip(HEADINGS, [creators, official], ["kol", "organic"]):
        lines.append("### " + section)
        if not group:
            lines.append("昨日样本未收录已确认合作。" if scope == "kol" else "昨日样本未收录官号新帖。")
        for brand in brands:
            current = [item for item in group if item["brand"] == brand]
            entries = [item for item in current if item["key"] in selected]
            entries += [item for item in extra if item["brand"] == brand and item["scope"] == scope]
            if not entries:
                continue
            heading = brand
            if scope == "kol" and current:
                people = {(item["platform"], item["account"].lower().lstrip("@")) for item in current}
                heading += f"｜{len(people)} 位达人 · {len(current)} 条内容"
            lines.append(f"**{heading}**")
            for item in entries:
                prefix = f"**{item['date']:%m/%d} 补录**　" if item in extra else ""
                account = " @" + item["account"].lstrip("@") if scope == "kol" else ""
                detail = review.get("details", {}).get(item["key"], item["summary"])
                require(re.fullmatch(r"https://(?:www\.)?(?:instagram\.com|facebook\.com|youtube\.com|youtu\.be|tiktok\.com)/[^\s()]+",item["url"]), "原帖链接不合规")
                lines.append(f"- {prefix}**{item['platform']}{account}**　[{clean(item['title'])}]({item['url']})　{clean(detail)}")
    lines.extend(["### " + HEADINGS[2], *advertising(review, brands, day), "### " + HEADINGS[3]])
    if creators or official or review.get("ads") or extra:
        require(review.get("finding") and review.get("action"), "需要有证据的发现和测试建议")
        lines.append(f"- **{clean(review['finding'])}**　{clean(review['action'])}")
    else:
        lines.append("当前样本不足，暂不判断内容趋势。")
    lines += [clean(review.get("coverage") or "仅据公开配文。— 表示未收录或待核实，补录不计入昨日。"),
              f"[打开 TomoRise 竞品看板]({DASHBOARD})"]
    text = "\n\n".join(lines)
    require(len(text.encode()) < 18000, "请减少精选案例")
    return text, brands, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--day", type=date.fromisoformat)
    parser.add_argument("--preview", type=Path, required=True)
    parser.add_argument("--prepare", type=Path)
    parser.add_argument("--send", action="store_true")
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    yesterday = datetime.now(TZ).date() - timedelta(days=1)
    day = args.day or yesterday
    require(not args.send or (day == yesterday and not args.prepare), "仅可发送已复核的昨日内容")
    root = args.root
    data = read_dataset(root)
    picture = f"tomorise-daily-{day}.png"
    package = root / f"tomorise-daily-{day}.json"
    archive_path = root / "report_archive.json"
    archive = json.loads(archive_path.read_text())
    filename = f"tomorise-竞品日报-{day}.md"
    if args.prepare:
        review = json.loads(args.prepare.read_text())
    else:
        require(package.exists(), "昨日数据尚未复核，不沿用旧报告")
        saved = json.loads(package.read_text())
        review = saved["review"]
    report, brands, rows = render(data, day, review, picture)
    if args.prepare:
        draw_table(root / picture, brands, rows)
        package.write_text(json.dumps(dict(review=review, image_sha256=digest((root / picture).read_bytes())),
                                      ensure_ascii=False, indent=2))
        archive[filename] = report
        archive_path.write_text(json.dumps(archive, ensure_ascii=False, indent=2))
    else:
        require(archive.get(filename) == report, "归档与数据不符，请重新复核")
        require(saved["image_sha256"] == digest((root / picture).read_bytes()), "概览图校验失败")
    args.preview.write_text(report + "\n")
    if args.send or args.check_config:
        webhook = os.environ["DING_WEBHOOK_3"].strip()
        secret = os.environ["DING_SECRET_3"].strip()
        require(webhook and secret, "缺少钉钉配置")
        ding_url(webhook, secret)
        with urlopen(RAW + picture, timeout=15) as response:
            require(digest(response.read()) == saved["image_sha256"], "公开图片未就绪")
    if not args.send:
        print("preview_only", day)
        return
    marker = root / ".delivery-state" / f"{day}.sent"
    if marker.exists():
        print("already_sent", day)
        return
    marker.parent.mkdir(exist_ok=True)
    send_markdown(webhook, secret, report, TITLE)
    marker.write_text(datetime.now(TZ).isoformat())
    print("sent", day)


if __name__ == "__main__":
    main()
