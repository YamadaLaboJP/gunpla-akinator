#!/usr/bin/env python3
"""バンダイ ホビーサイト公式商品一覧からガンプラ商品データを収集する。

- 標準ライブラリのみ
- 取得したHTMLは cache/ に保存し、再実行時はキャッシュを使う
- リクエスト間隔は既定1.5秒。相手サーバに負荷をかけないこと
- 出力は kits.json
"""

import argparse
import hashlib
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://preview.bandai-hobby.net/item_all/"
CACHE_DIR = Path(__file__).parent / "cache"
OUTPUT_PATH = Path(__file__).parent / "kits.json"
USER_AGENT = "gunpla-akinator-collector/0.1 (personal research; contact: local)"

# 2026-12-29に公式一覧で確認したブランドスラッグ。SD系とデカールは除く
BRANDS = {
    "hg": "HG［ハイグレード］",
    "hg-c": "ＨＧ［ハイグレード］",
    "hguc": "HG UNIVERSAL CENTURY",
    "hgce": "HG COSMIC ERA",
    "rg": "RG［リアルグレード］",
    "rg-c": "RG［ リアルグレード ］",
    "mg": "MG［マスターグレード］",
    "mgka": "MG Ver.Ka",
    "mgex": "MGEX",
    "pg": "PG［パーフェクトグレード］",
    "entry_grade_g": "ENTRY GRADE",
    "entry_grade": "ENTRY GRADE（重複表記）",
    "optionpartsset": "オプションパーツセット",
    "optionpartsset_c": "オプションパーツ　セット",
    "re100": "RE/100",
    "fullmechanics": "FULL MECHANICS",
    "hirm": "Hi-Resolution Model",
    "parts": "ビルダーズパーツ",
    "megasize": "メガサイズモデル",
    "gunpla40th": "ガンプラ40周年記念",
    "gfy": "GUNDAM FACTORY YOKOHAMA",
    "gundam_g40": "ガンダムG40",
    "ecopla": "エコプラ",
    "ecoplaproject_g": "エコプラプロジェクト",
    "expo2025-gunpla": "GUNDAM NEXT FUTURE PAVILION",
    "gundarium_gundam": "ガンダリウム合金モデル",
    "pb_gunpla": "プレバンガンプラ",
    "pb_hg": "HG［ハイグレード］／プレバンガンプラ",
    "pb_rg": "RG［リアルグレード］／プレバンガンプラ",
    "pb_mg": "MG［マスターグレード］／プレバンガンプラ",
    "pb_pg": "PG［パーフェクトグレード］／プレバンガンプラ",
    "pb_others": "その他シリーズ／プレバンガンプラ",
}

CHANNEL_WORDS = ["ホビーオンライン", "ガンダムベース", "ガンダムベースグッズ", "イベント", "特別商品"]


def cache_path(url):
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return CACHE_DIR / (digest + ".html")


def fetch(url, delay, use_cache=True):
    path = cache_path(url)
    if use_cache and path.exists():
        return path.read_text(encoding="utf-8", errors="replace")
    body = None
    last_error = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8", errors="replace")
            break
        except Exception as error:  # タイムアウト等は間隔を空けて再試行
            last_error = error
            time.sleep(delay * (attempt + 2))
    if body is None:
        raise last_error
    CACHE_DIR.mkdir(exist_ok=True)
    path.write_text(body, encoding="utf-8")
    time.sleep(delay)
    return body


def strip_tags(fragment):
    text = re.sub(r"<script.*?</script>", " ", fragment, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse_cards(page_html):
    """一覧ページから商品カードらしきリンクを抜く。"""
    cards = []
    for match in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page_html, re.S | re.I):
        href, inner = match.group(1), match.group(2)
        if "/item/" not in href and "p-bandai.jp/item/" not in href:
            continue
        text = strip_tags(inner)
        price_match = re.search(r"([\d,]+)円", text)
        date_match = re.search(r"(\d{4})年(\d{1,2})月", text)
        if not price_match or not date_match:
            continue
        channel = ""
        for word in CHANNEL_WORDS:
            if word in text:
                channel = word
                break
        name = text
        name = re.sub(r"[\d,]+円\(税\d+%込\)", "", name)
        name = re.sub(r"\d{4}年\d{1,2}月(\d{1,2}日)?", "", name)
        for word in CHANNEL_WORDS:
            name = name.replace(word, "")
        name = re.sub(r"\s+", " ", name).strip()
        # 一覧カードは商品名が2回繰り返されることがある
        half = len(name) // 2
        if half > 0 and name[:half].strip() == name[half:].strip():
            name = name[:half].strip()
        url = urllib.parse.urljoin(BASE_URL, href)
        # プレバン側リンクのsource等のクエリは商品の同一性に関係ないので落とす
        parsed = urllib.parse.urlparse(url)
        url = urllib.parse.urlunparse(parsed._replace(query="", fragment=""))
        image_match = re.search(r'<img[^>]+src="([^"]+)"', inner, re.I)
        image_url = html.unescape(image_match.group(1)) if image_match else ""
        cards.append({
            "name": name,
            "price": int(price_match.group(1).replace(",", "")),
            "release": "%s-%02d" % (date_match.group(1), int(date_match.group(2))),
            "channel": channel,
            "url": url,
            "imageUrl": image_url,
        })
    return cards


def total_pages(page_html):
    # ページ送りリンクだけを見る。トラッキングスクリプトの p= を拾わない
    pages = [int(value) for value in
             re.findall(r'href="\./\?p=(\d+)&(?:amp;)?brand=', page_html)]
    return max(pages) if pages else 1


def collect_brand(slug, label, delay, max_pages=None):
    first_url = BASE_URL + "?" + urllib.parse.urlencode({"brand": slug, "title": ""})
    first_html = fetch(first_url, delay)
    pages = total_pages(first_html)
    if max_pages:
        pages = min(pages, max_pages)
    print("%s (%s): %d pages" % (label, slug, pages))
    kits = []
    seen_urls = set()
    for page in range(1, pages + 1):
        if page == 1:
            page_html = first_html
        else:
            url = BASE_URL + "?" + urllib.parse.urlencode(
                {"brand": slug, "title": "", "p": page})
            page_html = fetch(url, delay)
        for card in parse_cards(page_html):
            if card["url"] in seen_urls:
                continue
            seen_urls.add(card["url"])
            card["brand"] = label
            card["brandSlug"] = slug
            kits.append(card)
        if page % 20 == 0:
            print("  %d/%d pages, %d kits" % (page, pages, len(kits)))
    return kits


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=1.5,
                        help="リクエスト間隔（秒）。既定1.5")
    parser.add_argument("--max-pages", type=int, default=None,
                        help="ブランドごとの最大ページ数（試運転用）")
    parser.add_argument("--brand", action="append", default=None,
                        help="対象ブランドスラッグ。複数指定可")
    args = parser.parse_args()

    brands = BRANDS
    if args.brand:
        brands = {slug: BRANDS.get(slug, slug) for slug in args.brand}

    all_kits = {}
    for slug, label in brands.items():
        for kit in collect_brand(slug, label, args.delay, args.max_pages):
            existing = all_kits.get(kit["url"])
            if existing:
                if label not in existing["brands"]:
                    existing["brands"].append(label)
            else:
                kit["brands"] = [label]
                all_kits[kit["url"]] = kit

    kits = sorted(all_kits.values(), key=lambda kit: (kit["release"], kit["name"]))
    OUTPUT_PATH.write_text(
        json.dumps(kits, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote %d kits to %s" % (len(kits), OUTPUT_PATH))


if __name__ == "__main__":
    main()
