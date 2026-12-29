#!/usr/bin/env python3
"""作品（series）絞り込みで収集し、kits.json にマージする。

ブランドタグのない旧キットを拾うのと、全キットに作品属性を付けるのが目的。
SD・デカール等は名前パターンで除外する。
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from collect import BASE_URL, fetch, parse_cards, total_pages

SERIES = [
    ("xarx-zero", "機動戦士ガンダムRG XARX-ZERO"),
    ("rogueorbit", "GUNDAM ROGUE ORBIT"),
    ("seed-freedom-zero", "機動戦士ガンダムSEED FREEDOM ZERO"),
    ("hathaway", "機動戦士ガンダム 閃光のハサウェイ"),
    ("gquuuuuux", "機動戦士Gundam GQuuuuuuX"),
    ("requiem", "機動戦士ガンダム 復讐のレクイエム"),
    ("seed-freedom", "機動戦士ガンダムSEED FREEDOM"),
    ("gundambuildmetaverse", "ガンダムビルドメタバース"),
    ("g-witch", "機動戦士ガンダム 水星の魔女"),
    ("g-doan", "機動戦士ガンダム ククルス・ドアンの島"),
    ("gundam_breaker_battlogue", "GUNDAM BREAKER BATTLOGUE"),
    ("gunplakun", "ガンプラくん"),
    ("builddivers-rerise", "ガンダムビルドダイバーズ Re:RISE"),
    ("narrative", "機動戦士ガンダムNT[ナラティブ]"),
    ("builddivers", "ガンダムビルドダイバーズ"),
    ("thunderbolt", "機動戦士ガンダム サンダーボルト"),
    ("tekketsu", "機動戦士ガンダム 鉄血のオルフェンズ"),
    ("origin", "機動戦士ガンダム THE ORIGIN"),
    ("g-reco", "ガンダム Gのレコンギスタ"),
    ("buildfighters", "ガンダムビルドファイターズ"),
    ("age", "機動戦士ガンダムAGE"),
    ("unicorn", "機動戦士ガンダムUC[ユニコーン]"),
    ("g-00", "機動戦士ガンダム00[ダブルオー]"),
    ("seed-d", "機動戦士ガンダムSEED DESTINY"),
    ("seed", "機動戦士ガンダムSEED"),
    ("turn-a", "∀ガンダム"),
    ("x", "機動新世紀ガンダムＸ"),
    ("endlesswaltz", "新機動戦記ガンダムWシリーズ"),
    ("ggundam", "機動武闘伝Ｇガンダム"),
    ("v-gundam", "機動戦士Vガンダム"),
    ("g-0083", "機動戦士ガンダム0083 STARDUST MEMORY"),
    ("gundamf91", "機動戦士ガンダムF91"),
    ("g-0080", "機動戦士ガンダム0080 ポケットの中の戦争"),
    ("gundam-cca", "機動戦士ガンダム 逆襲のシャア"),
    ("gundam-zz", "機動戦士ガンダムＺＺ"),
    ("z-gundam", "機動戦士Ｚガンダム"),
    ("gundam", "機動戦士ガンダム"),
    ("sentinel", "ガンダム・センチネル"),
    ("crossbone", "機動戦士クロスボーン・ガンダム"),
    ("missinglink", "機動戦士ガンダム外伝 ミッシングリンク"),
    ("g-unit", "新機動戦記ガンダムW デュアルストーリー G-UNIT"),
]

# SD・デカール・アッセンブル等、候補から外す名前パターン
EXCLUDE = re.compile(
    r"(^|\s)(SD|BB戦士|MGSD|SDEX|SDCS|プチッガイ|ベアッガイ|ガンダムデカール|"
    r"GUNDAM ASSEMBLE|ガンダムアッセンブル|三国創傑伝|SDガンダム|"
    r"SDW HEROES|LEGEND BB|EXスタンダード)"
)


def collect_series(slug, label, delay):
    kits = []
    page = 1
    pages = None
    while pages is None or page <= pages:
        query = urllib.parse.urlencode({"series": slug, "title": "", "p": page})
        page_html = fetch(BASE_URL + "?" + query, delay)
        if pages is None:
            pages = total_pages_series(page_html)
            print("%s (%s): %d pages" % (label, slug, pages), flush=True)
        kits.extend(parse_cards(page_html))
        page += 1
    return kits


def total_pages_series(page_html):
    pages = [int(value) for value in
             re.findall(r'href="\./\?p=(\d+)&(?:amp;)?series=', page_html)]
    return max(pages) if pages else 1


def main():
    delay = 1.5
    kits_path = Path(__file__).parent / "kits.json"
    existing = {kit["url"]: kit for kit in json.loads(kits_path.read_text())}
    for kit in existing.values():
        kit.setdefault("series", [])
    added = 0
    excluded = 0
    for slug, label in SERIES:
        for card in collect_series(slug, label, delay):
            kit = existing.get(card["url"])
            if kit is None:
                if EXCLUDE.search(card["name"]):
                    excluded += 1
                    continue
                kit = dict(card)
                kit["brand"] = ""
                kit["brandSlug"] = ""
                kit["brands"] = []
                kit["series"] = []
                existing[card["url"]] = kit
                added += 1
            if label not in kit["series"]:
                kit["series"].append(label)
    kits = sorted(existing.values(), key=lambda k: (k["release"], k["name"]))
    kits_path.write_text(json.dumps(kits, ensure_ascii=False, indent=2))
    print("added %d, excluded %d, total %d" % (added, excluded, len(kits)))


if __name__ == "__main__":
    main()
