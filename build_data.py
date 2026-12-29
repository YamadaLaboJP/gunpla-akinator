#!/usr/bin/env python3
"""kits.json から遊べる版用の data.js を生成する。商品属性＋機体属性。"""
import json
import re
from pathlib import Path

BASE = Path(__file__).parent

UC_SERIES = {
    "機動戦士ガンダム", "機動戦士Ｚガンダム", "機動戦士ガンダムＺＺ",
    "機動戦士ガンダム 逆襲のシャア", "機動戦士ガンダム0080 ポケットの中の戦争",
    "機動戦士ガンダム0083 STARDUST MEMORY", "機動戦士ガンダムF91",
    "機動戦士Vガンダム", "機動戦士ガンダムUC[ユニコーン]",
    "機動戦士ガンダムNT[ナラティブ]", "機動戦士ガンダム THE ORIGIN",
    "機動戦士ガンダム サンダーボルト", "機動戦士ガンダム 閃光のハサウェイ",
    "機動戦士ガンダム ククルス・ドアンの島", "ガンダム・センチネル",
    "機動戦士クロスボーン・ガンダム", "機動戦士ガンダム外伝 ミッシングリンク",
    "機動戦士Gundam GQuuuuuuX", "機動戦士ガンダム 復讐のレクイエム",
}

GRADE_BY_BRAND = [
    ("HG", ["HG［ハイグレード］", "ＨＧ［ハイグレード］", "HG UNIVERSAL CENTURY",
            "HG COSMIC ERA", "HG［ハイグレード］／プレバンガンプラ"]),
    ("RG", ["RG［リアルグレード］", "RG［ リアルグレード ］",
            "RG［リアルグレード］／プレバンガンプラ"]),
    ("MG", ["MG［マスターグレード］", "MG［マスターグレード］／プレバンガンプラ",
            "MG Ver.Ka", "MGEX"]),
    ("PG", ["PG［パーフェクトグレード］", "PG［パーフェクトグレード］／プレバンガンプラ"]),
    ("EG", ["ENTRY GRADE", "ENTRY GRADE（重複表記）"]),
    ("RE/100", ["RE/100"]),
    ("FULL MECHANICS", ["FULL MECHANICS"]),
    ("Hi-Resolution Model", ["Hi-Resolution Model"]),
    ("ビルダーズパーツ", ["ビルダーズパーツ"]),
    ("オプションパーツセット", ["オプションパーツセット"]),
    ("メガサイズモデル", ["メガサイズモデル"]),
]


def grade_of(kit):
    for grade, brands in GRADE_BY_BRAND:
        if any(brand in kit.get("brands", []) for brand in brands):
            return grade
    name = kit["name"]
    for prefix, grade in [
        (r"^HG[A-Z]*\s", "HG"), (r"^RG\s", "RG"), (r"^MG\s", "MG"),
        (r"^PG\s", "PG"), (r"^EG\s", "EG"), (r"^RE/100\s", "RE/100"),
        (r"^Figure-rise", "Figure-rise"), (r"^EXPO2025", "その他"),
    ]:
        if re.search(prefix, name):
            return grade
    if int(kit["release"][:4]) < 1995:
        return "旧キット等"
    return "その他"


def scale_of(name):
    match = re.search(r"1/(\d+)", name)
    return "1/" + match.group(1) if match else ""


def flags_of(kit):
    name = kit["name"]
    flags = []
    checks = [
        ("clear", r"クリア"),
        ("verKa", r"Ver\.Ka"),
        ("coating", r"コーティング|メッキ|メタリック|スペシャルカラー"),
        ("char", r"シャア専用|シャア"),
        ("gundamName", r"ガンダム"),
        ("zakuName", r"ザク"),
        ("weaponSet", r"武器セット|オプションパーツ|ビルダーズパーツ|武器・|パーツセット"),
        ("set", r"セット|＆|&"),
        ("ver2", r"Ver\.2\.0|Ver2|リニューアル|REVIVE"),
        ("fullArmor", r"フルアーマー|フル・アーマー"),
        ("destroy", r"デストロイモード"),
        ("unicornMode", r"ユニコーンモード"),
        ("limitedName", r"限定|LIMITED"),
        ("ecopla", r"エコプラ"),
        ("ship", r"ホワイトベース|ムサイ|サラミス|マゼラン|アークエンジェル|ラー・カイラム|ドゴス・ギア|グワジン|ザンジバル|コムサイ|巡洋艦|戦艦"),
    ]
    for flag, pattern in checks:
        if re.search(pattern, name):
            flags.append(flag)
    if kit.get("channel"):
        flags.append("limitedChannel")
    if any(series in UC_SERIES for series in kit.get("series", [])):
        flags.append("uc")
    return flags


def base_of(name):
    s = name
    s = re.sub(r"^(HGUC|HGBF|HGBD:?R?|HGCE|HGAC|HGFC|HG|RG|MG|PG|EG|RE/100|FULL MECHANICS|Figure-rise Standard|ＨＧ|ＭＧ|ＲＧ|ＰＧ|ENTRY GRADE)\s*", "", s)
    s = re.sub(r"^1/\d+\s*", "", s)
    s = re.sub(r"\(.*?\)|（.*?）|\[.*?\]|【.*?】", "", s)
    s = re.sub(r"\s*(Ver\.Ka|クリアカラー.*)$", "", s)
    return s.strip() or name


def main():
    kits = json.loads((BASE / "kits.json").read_text())
    mecha_attrs = json.loads((BASE / "mecha-attrs.json").read_text())
    rows = []
    for kit in kits:
        rows.append({
            "name": kit["name"],
            "price": kit["price"],
            "year": int(kit["release"][:4]),
            "release": kit["release"],
            "channel": kit.get("channel", ""),
            "grade": grade_of(kit),
            "scale": scale_of(kit["name"]),
            "series": kit.get("series", []),
            "flags": flags_of(kit),
            "mecha": mecha_attrs.get(base_of(kit["name"]), {}),
            "imageUrl": kit.get("imageUrl", ""),
            "url": kit.get("url", ""),
        })
    payload = "const KITS = " + json.dumps(rows, ensure_ascii=False) + ";\n"
    (BASE / "data.js").write_text(payload)
    print("wrote", len(rows), "kits,", len(payload), "bytes")


if __name__ == "__main__":
    main()
