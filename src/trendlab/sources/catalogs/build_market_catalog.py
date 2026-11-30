# -*- coding: utf-8 -*-
"""
รวมแคตตาล็อก Konvy + Eve and Boy (และ Boots ถ้าสั่ง --with-boots) เป็น "แคตตาล็อกตลาด" ไฟล์เดียว (market_product.csv) - schema เดียวกับ konvy_product.csv
จึงอ่านผ่าน euromonitor_mapping.load_catalog() เดิมได้ - euromonitor_mapping.CSV_PATH ชี้มาที่ไฟล์นี้ตั้งแต่ 2026-10-15

กฎ (เจ้าของงานเลือก 2026-10-15):
  1. ตัดแถว stock <= 0 ทั้งสองร้าน (สินค้าที่ซื้อไม่ได้ไม่ควรถูกแนะนำ/ใช้เป็นหลักฐานตลาด) - ตัดก่อนรวมซ้ำ
     สินค้าที่หมดร้านหนึ่งแต่มีอีกร้าน จึงยังอยู่ (แถวของร้านที่มีของ); --keep-oos-brands ยกเว้นแบรนด์ (เช่น แบรนด์ลูกค้า)
  2. ตัดคอนแทคเลนส์ที่ติดป้ายผิดเป็นเครื่องสำอาง (is_lens จาก build_eve_catalog.py)
  3. สินค้าเดียวกันสองร้าน -> เหลือแถวเดียว เก็บแถว Konvy (มี sold/rating/size_std จากผู้ให้ข้อมูล) แล้วจดว่าขายที่ Eve ด้วย
     (also_on, eve_price, eve_url) - "สินค้าเดียวกัน" = แบรนด์เดียวกัน (ตามตาราง config/brand_aliases.json) + คำในชื่อเหมือนกันทุกคำ
     (เลขเฉดนับเป็นคำ) + ขนาดรวม (size_std) เท่ากัน + ราคาห่างกันไม่เกิน 3 เท่า; ขนาดใช้ไม่ได้ = ไม่รวม
     หลักการ: ไม่แน่ใจ = ไม่รวม (ซ้ำเหลือไว้ดีกว่ารวมเฉดต่างกันผิด); ไม่ทำ fuzzy match เพราะเฉด/สีต่างกันแต่ชื่อเกือบเหมือนกัน
  4. ชื่อแบรนด์ของ Eve ที่ตรงกับ Konvy (ตัวพิมพ์/alias) ใช้การสะกดของ Konvy เพื่อให้รายงานรวมแบรนด์เดียวกันไว้ด้วยกัน
     (ชื่อเดิมอยู่ใน brand_listing)
  5. คอลัมน์ `ingredients` ของ Eve (รายการ INCI ดิบ) เปลี่ยนเป็น `ingredients_raw` เพื่อให้ embed ด้วย Ingredient_Functions เหมือน Konvy
     (ข้อความ embed รูปแบบเดียวกันทั้งตลาด)

กฎของ Boots (add_boots, 2026-11-05):
  - ไม่กรองสต็อก (คอลัมน์ stock ของร้านนี้คือคลังโปรโมชั่น ดู build_boots_catalog.py)
  - สินค้าเดียวกันกับ Konvy เทียบด้วย product_name_clean + ขนาด เพราะ 98% ของชื่อ Boots มีภาษาไทยปน (กฎเดิมจับได้ 11 ชิ้น)
    แต่ชื่อสะอาดตัดเฉดออก จึงต้องเช็กเฉดจากชื่อเต็มซ้ำ (same_variant) - ไม่แน่ใจ = ไม่รวม เหมือนข้อ 3
  - ชื่อสะอาดไม่ตรงเป๊ะ ("Tros Roll-On Deodorant Fresh & Protect" vs "TROS Roll-on Fresh & Protect") ใช้ชั้นที่ 2: แบรนด์ + ขนาดเท่ากัน
    + คำในชื่อสะอาดซ้อนกันมากพอ (names_overlap) + ราคาห่างไม่เกิน 2 เท่า - ตรวจตัวอย่างจริงบนข้อมูล 2026-11-05 แล้ว (ผิดบ้าง เช่นรุ่นย่อยที่ Konvy ไม่มี)
  - ซ้ำกัน -> เก็บแถว Konvy (also_on = Boots, boots_price, boots_url, boots_product_id)

ผลลัพธ์: market_product.csv, market_product_pairs.csv (คู่ที่รวม - ไว้ตรวจ), market_product_summary.json
ตลาดที่ใช้จริงตั้งแต่ 2026-11-05 = Konvy + Boots:
    python -m trendlab.sources.catalogs.build_market_catalog --no-eve --with-boots --keep-oos-brands "Eucerin,MizuMi,Srichand,Sureeporn"
ใช้: python -m trendlab.sources.catalogs.build_market_catalog [--keep-oos-brands "Eucerin,MizuMi"] [--no-stock-filter]
     ตลาด Konvy ล้วน (ทดลอง 2026-10-19): ... --no-eve --out <ไฟล์อื่น>.csv
     ตลาด Konvy + Boots: ... --no-eve --with-boots --out <ไฟล์อื่น>.csv (สร้าง boots_product.csv ด้วย build_boots_catalog.py ก่อน)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT, PRODUCT_DIR  # noqa: E402

import pandas as pd


from trendlab.sources.catalogs import size_standardiser as ss  # noqa: E402

KONVY_CSV = PRODUCT_DIR / "market" / "konvy_product.csv"
EVE_CSV = PRODUCT_DIR / "market" / "eveandboy_product.csv"
BOOTS_CSV = PRODUCT_DIR / "market" / "boots_product.csv"
SASA_CSV = PRODUCT_DIR / "market" / "sasa_product.csv"
OUT_CSV = PRODUCT_DIR / "market" / "market_product.csv"
PAIRS_CSV = PRODUCT_DIR / "market" / "market_product_pairs.csv"
SUMMARY_JSON = PRODUCT_DIR / "market" / "market_product_summary.json"
ALIASES_JSON = PROJECT_ROOT / "config" / "brand_aliases.json"

KONVY, EVE, BOOTS, SASA = "Konvy", "Eve and Boy", "Boots", "Sasa"
MAX_PRICE_RATIO = 3.0
FUZZY_PRICE_RATIO = 2.0     # ชั้นคำซ้อนกันเข้มกว่าชั้นชื่อตรงกัน
FUZZY_MIN_JACCARD = 0.7     # คำซ้อนกันเกินเท่านี้ = สินค้าเดียวกัน
FUZZY_SUBSET_JACCARD = 0.5  # ชื่อหนึ่งอยู่ในอีกชื่อครบทุกคำ ต้องซ้อนกันอย่างน้อยเท่านี้ ("Sparkle Sonic Toothbrush" vs "... Refill Pro Deep Clean" ไม่ผ่าน)
_STOP = {"and", "the", "for", "with", "of", "in", "by", "x", "new", "pcs", "pc"}
_NON_WORD_RE = re.compile(r"[^\w฀-๿]+")
_THAI_RE = re.compile(r"[฀-๿]+")
_THAI_SIZE_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:มล|มิลลิลิตร|กรัม|กก|ก\.|ชิ้น|แผ่น|ซอง|เม็ด|แคปซูล|คู่|ขวด|หลอด|กระปุก)")
_NOTE_RE = re.compile(r"\([^)]*(?:หมดอายุ|exp)[^)]*\)", re.I)
_CODE_RE = re.compile(r"(?<![\w.])#?(\d{1,3})(?![\w%.])")
_SPF_RE = re.compile(r"\bspf\s*(\d+)\+?", re.I)   # "SPF 50+" = "SPF50" = คำเดียวกัน และไม่ใช่เลขเฉด
_PA_RE = re.compile(r"\bpa\s*\+{1,4}", re.I)


def norm_brand(s):
    """ชื่อแบรนด์ -> คีย์เทียบ: ตัวพิมพ์เล็ก ตัดทุกอย่างที่ไม่ใช่ตัวอักษร/ตัวเลข"""
    return re.sub(r"[^0-9a-z฀-๿]", "", str(s if s is not None else "").lower())


def load_aliases(path=ALIASES_JSON):
    """{คีย์ชื่อที่ร้านอื่นเขียน: ชื่อแบรนด์ตามที่ Konvy เขียน}; ไม่มีไฟล์ = {}"""
    p = Path(path)
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8")).get("aliases", {})
    return {norm_brand(alias): canon for canon, aliases in data.items() for alias in aliases}


def spelling_by_key(brands):
    """รายชื่อแบรนด์ (Series ของแถว) -> {คีย์: การสะกดที่พบบ่อยที่สุด}"""
    counts = pd.Series(list(brands)).dropna().astype(str).value_counts()
    out = {}
    for name, _ in counts.items():          # เรียงจากมากไปน้อย -> ตัวแรกที่เจอชนะ
        out.setdefault(norm_brand(name), name)
    return out


def name_tokens(name, brand_names=()):
    """ชื่อสินค้า -> frozenset คำที่ใช้เทียบ: ตัดนิพจน์ขนาด (30ml, 4g, [1 Pair]) / ชื่อแบรนด์ / stopword แล้ว
    เลขเฉดคงไว้ (ตัดศูนย์นำหน้า "02" = "2") เพื่อไม่ให้เฉดต่างกันถูกรวม; "SPF50+ PA++++" = "spf50 pa" """
    s = ss._SIZE_RE.sub(" ", str(name if name is not None else "").lower())
    s = s.replace("+", "")
    drop = set(_STOP)
    for b in brand_names:
        drop.update(w for w in _NON_WORD_RE.split(str(b).lower()) if w)
    out = set()
    for w in _NON_WORD_RE.split(s):
        if not w or w in drop:
            continue
        if w.isdigit():
            w = w.lstrip("0") or "0"
        out.add(w)
    return frozenset(out)


def _size_key(size_std, flag):
    if flag not in ss.USABLE_FLAGS or pd.isna(size_std):
        return None
    return round(float(size_std), 2)


def dedup_key(brand_key, name, brand_names, size_std, unit_std, flag):
    """คีย์สินค้าเดียวกันข้ามร้าน; None = ขนาดใช้ไม่ได้/ชื่อว่าง -> ไม่เอาไปรวม"""
    size = _size_key(size_std, flag)
    toks = name_tokens(name, brand_names)
    if size is None or not toks or not brand_key:
        return None
    return (brand_key, toks, size, unit_std if isinstance(unit_std, str) else "")


def _in_stock(df):
    return pd.to_numeric(df["stock"], errors="coerce").fillna(0) > 0


def merge_catalogs(konvy, eve, aliases=None, keep_oos_brands=(), stock_filter=True, include_eve=True):
    """(konvy df, eve df จาก eveandboy_product.csv) -> (merged df, pairs df, summary dict); ไม่แก้ input
    🆕 (2026-10-19) include_eve=False = ตลาด Konvy ล้วน: ทิ้งแถว Eve ทั้งหมดแต่ใช้กฎเดียวกัน (ตัดแถวไม่มีป้าย Industry / สต็อกหมด ยกเว้น
    keep_oos_brands) และได้คอลัมน์ชุดเดียวกับตลาดรวม จึงอ่านผ่าน load_catalog() เดิมได้ - embedding cache ใช้ต่อได้ (ผูกกับเนื้อหาสินค้า)"""
    aliases = load_aliases() if aliases is None else aliases
    keep_keys = {norm_brand(b) for b in keep_oos_brands}
    summary = {"konvy_rows_in": int(len(konvy)), "eve_rows_in": int(len(eve)), "stock_filter": bool(stock_filter),
               "keep_oos_brands": sorted(keep_oos_brands), "include_eve": bool(include_eve)}
    if not include_eve:
        eve = eve.iloc[0:0]

    k = konvy.copy()
    e = eve.copy()
    k["retailer"] = KONVY
    e["retailer"] = EVE

    # 1) ชื่อแบรนด์ของ Eve -> การสะกดของ Konvy (ตัวพิมพ์/alias); เก็บชื่อเดิมไว้
    spell = spelling_by_key(k["brand"])
    e["brand_listing"] = e["brand"]

    def canon(b):
        key = norm_brand(b)
        if key in aliases:
            return aliases[key]
        return spell.get(key, b)
    e["brand"] = [canon(b) for b in e["brand"]]

    # 2) ตัดแถวที่ไม่มีป้าย Industry เลย (จัดหมวดไม่ได้ เช่น "Miscellaneous Cartridges") + เลนส์ + stock
    for df, name in ((k, "konvy"), (e, "eve")):
        unlabelled = df["Industry"].isna() | (df["Industry"].astype(str).str.strip() == "")
        summary[f"{name}_unlabelled_dropped"] = int(unlabelled.sum())
        if name == "konvy":
            k = k[~unlabelled]
        else:
            e = e[~unlabelled]
    if "is_lens" in e.columns:
        lens = e["is_lens"].fillna(False).astype(bool)
        summary["eve_lens_dropped"] = int(lens.sum())
        e = e[~lens]
    if stock_filter:
        for df, name in ((k, "konvy"), (e, "eve")):
            keep = _in_stock(df) | df["brand"].map(lambda b: norm_brand(b) in keep_keys)
            summary[f"{name}_oos_dropped"] = int((~keep).sum())
            if name == "konvy":
                k = k[keep]
            else:
                e = e[keep]

    # 3) สินค้าเดียวกัน -> เหลือแถว Konvy
    def keys(df):
        out = []
        for b, bl, n, s, u, f in zip(df["brand"], df.get("brand_listing", df["brand"]), df["product_name"], df["size_std"],
                                     df["unit_std"], df["size_flag"]):
            out.append(dedup_key(norm_brand(b), n, (b, bl), s, u, f))
        return out
    k_keys = keys(k)
    e_keys = keys(e)
    index = {}
    for pos, key in enumerate(k_keys):
        if key is not None:
            index.setdefault(key, []).append(pos)

    k_price = pd.to_numeric(k["sale_price_thb"], errors="coerce").tolist()
    e_price = pd.to_numeric(e["sale_price_thb"], errors="coerce").tolist()
    drop_e, pairs = set(), []
    k_extra = {}
    for epos, key in enumerate(e_keys):
        if key is None or key not in index:
            continue
        for kpos in index[key]:
            kp, ep = k_price[kpos], e_price[epos]
            if kp and ep and kp > 0 and ep > 0 and max(kp, ep) / min(kp, ep) > MAX_PRICE_RATIO:
                continue
            drop_e.add(epos)
            if kpos not in k_extra:
                row = e.iloc[epos]
                k_extra[kpos] = {"also_on": EVE, "eve_price": ep, "eve_url": row.get("product_url"),
                                 "eve_product_id": row.get("product_id")}
            pairs.append({"brand": k.iloc[kpos]["brand"], "konvy_name": k.iloc[kpos]["product_name"],
                          "eve_name": e.iloc[epos]["product_name"], "size_std": key[2], "konvy_price": kp, "eve_price": ep})
            break
    summary["duplicates_merged"] = len(drop_e)
    e = e.iloc[[i for i in range(len(e)) if i not in drop_e]]
    for col in ("also_on", "eve_price", "eve_url", "eve_product_id"):
        k[col] = None
    for kpos, vals in k_extra.items():
        for col, v in vals.items():
            k.iloc[kpos, k.columns.get_loc(col)] = v

    # 4) ส่วนผสมดิบของ Eve ไม่เข้า embed (ใช้ Ingredient_Functions เหมือน Konvy)
    if "ingredients" in e.columns:
        e = e.rename(columns={"ingredients": "ingredients_raw"})
    if "ingredients" in k.columns:
        k = k.rename(columns={"ingredients": "ingredients_raw"})

    merged = pd.concat([k, e], ignore_index=True, sort=False)
    # product_id ต้องไม่ซ้ำข้ามร้าน (ใช้เป็นกุญแจใน brand_data / report_data)
    merged["product_id"] = merged["product_id"].astype(str)
    if merged["product_id"].duplicated().any():
        dup = merged["product_id"].duplicated(keep=False)
        merged.loc[dup & (merged["retailer"] == EVE), "product_id"] = "EVE-" + merged.loc[dup & (merged["retailer"] == EVE), "product_id"]
    summary.update({
        "rows_out": int(len(merged)), "konvy_rows_out": int((merged["retailer"] == KONVY).sum()),
        "eve_rows_out": int((merged["retailer"] == EVE).sum()), "konvy_rows_also_on_eve": int(len(k_extra)),
        "brands_out": int(merged["brand"].nunique()),
    })
    return merged, pd.DataFrame(pairs), summary


def english_name(name):
    """ชื่อสินค้า -> ตัดหมายเหตุวันหมดอายุ + ขนาดหน่วยไทย + ตัวอักษรไทย (ไม่งั้น "150 มล." เหลือเลข 150 ปนกับเลขเฉด)"""
    s = _NOTE_RE.sub(" ", str(name if name is not None else ""))
    s = _PA_RE.sub(" ", _SPF_RE.sub(lambda m: f" spf{m.group(1)} ", s))
    return _THAI_RE.sub(" ", _THAI_SIZE_RE.sub(" ", s))


def shade_codes(name, clean=None, size=None):
    """ชื่อเต็ม -> ชุดเลขเฉด ("#03", " 06 ") โดยไม่นับเลขที่อยู่ในชื่อสะอาดอยู่แล้ว ("1-2-Beautiful") และเลขที่เท่ากับขนาดสินค้า"""
    def codes(text):
        return {c.lstrip("0") or "0" for c in _CODE_RE.findall(ss._SIZE_RE.sub(" ", english_name(text).lower()))}
    out = codes(name) - (codes(clean) if clean is not None else set())
    # เลข SPF ที่เขียนหลังคำไทย ("เอสพีเอฟ 50") เหลือเป็นเลขเดี่ยวหลังตัดไทย - ไม่ใช่เลขเฉด
    out -= set(re.findall(r"spf(\d+)", (english_name(name) + " " + english_name(clean if clean is not None else "")).lower()))
    if size is not None and float(size).is_integer():
        out.discard(str(int(size)))
    return out


def same_variant(konvy_name, konvy_clean, other_name, size, n_variants, brand_names=()):
    """ชื่อสะอาดและขนาดตรงกันแล้ว -> เป็นเฉด/แบบเดียวกันจริงไหม; ไม่แน่ใจ = False
    Konvy มีเลขเฉด: อีกร้านต้องมีเลขตรงกัน (ร้านนั้นไม่ระบุเลข = รายการเดียวอาจครอบหลายเฉด -> ไม่รวม)
    Konvy ไม่มีเลข แต่มีหลายแบบ/มี # นำหน้าเฉดเป็นคำ: คำที่ชื่อเต็มมีเกินชื่อสะอาดต้องอยู่ในชื่ออีกร้านครบ
    Konvy มีแบบเดียว: รวม"""
    theirs = shade_codes(konvy_name, konvy_clean, size)
    mine = shade_codes(other_name, konvy_clean, size)
    if theirs:
        return bool(theirs & mine)
    if n_variants > 1 or "#" in str(konvy_name):
        extra = name_tokens(english_name(konvy_name), brand_names) - name_tokens(english_name(konvy_clean), brand_names)
        if extra:
            return extra <= name_tokens(english_name(other_name), brand_names)
        return not mine
    return True


def overlap_tokens(name, brand_names=()):
    """ชื่อสะอาด -> คำที่ใช้วัดการซ้อนกัน ("Roll-On" = "Roll On", "Fresh & Protect" = "Fresh Protect")"""
    return name_tokens(english_name(name).lower().replace("-", " ").replace("&", " "), brand_names)


def names_overlap(a, b):
    """ชุดคำ 2 ชื่อ -> คะแนน jaccard ถ้านับว่าเป็นสินค้าเดียวกันได้ ไม่งั้น None (เกณฑ์ดูค่าคงที่ FUZZY_*)"""
    if not a or not b:
        return None
    spf_a, spf_b = {t for t in a if t.startswith("spf")}, {t for t in b if t.startswith("spf")}
    if spf_a and spf_b and not spf_a & spf_b:   # SPF30 กับ SPF50 คนละสินค้าแม้คำอื่นตรงกันหมด
        return None
    inter = len(a & b)
    jac = inter / len(a | b)
    subset = inter == min(len(a), len(b))
    return jac if jac >= FUZZY_MIN_JACCARD or (subset and jac >= FUZZY_SUBSET_JACCARD) else None


def respell_brand_prefix(name, listing, brand):
    """หัวชื่อสินค้าที่เป็นแบรนด์เดียวกันแต่เขียนต่าง -> เขียนตามชื่อแบรนด์ของตลาด ("EUCERIN Sun ..." -> "Eucerin Sun ...", "Maybelline Ink" -> "Maybelline New York Ink")
    รายงานแสดงชื่อแบรนด์เป็นตัวหนาโดยเทียบกับหัวชื่อ ถ้าเขียนต่างจะได้แบรนด์ซ้ำ 2 ครั้ง"""
    words = str(name).split()
    for src in (brand, listing):
        key = norm_brand(src)
        for k in range(1, len(str(src).split()) + 2):
            if norm_brand(" ".join(words[:k])) == key:
                return " ".join([str(brand)] + words[k:])
    return name


def add_boots(base, boots, aliases=None):
    """(ตลาดจาก merge_catalogs, boots df จาก boots_product.csv) -> (merged, pairs, summary); ดู add_store"""
    return add_store(base, boots, BOOTS, "BOOTS-", aliases)


def add_sasa(base, sasa, aliases=None):
    """(ตลาด Konvy [+ Boots], sasa df จาก sasa_product.csv) -> (merged, pairs, summary); ดู add_store"""
    return add_store(base, sasa, SASA, "SASA-", aliases)


def add_store(base, store_df, store, id_prefix, aliases=None):
    """(ตลาดจาก merge_catalogs [+ ร้านก่อนหน้า], store_df จาก <ร้าน>_product.csv) -> (merged, pairs, summary) แถวเดิมของ base เรียงตำแหน่งเดิม
    และเนื้อหาไม่เปลี่ยน (embedding เดิมใช้ต่อได้) เติมแถวร้านนี้ต่อท้าย; ไม่แก้ input - กฎดู docstring ต้นไฟล์
    🆕 (2026-11-11) ทำให้ใช้ได้กับร้าน Shopee ที่ 2 (Sasa): สินค้าซ้ำกับแถวใน base (ร้านไหนก็ได้ที่มาก่อน) เก็บแถวของ base แล้วจดร้านนี้ใน also_on
    คอลัมน์เสริมของแถวที่ถูกรวม = <ร้าน>_price / <ร้าน>_url / <ร้าน>_product_id (Boots: boots_price ... ตรงกับของเดิมทุกตัวอักษร)
    pairs: konvy_name / konvy_price = ชื่อ/ราคาของแถวที่เก็บไว้ (ร้านดูที่ base_store), <ร้าน>_name / <ร้าน>_price = ของร้านนี้"""
    aliases = load_aliases() if aliases is None else aliases
    lc = store.lower()
    summary = {f"{lc}_rows_in": int(len(store_df))}
    k = base.reset_index(drop=True).copy()
    b = store_df.copy()
    b["retailer"] = store
    spell, own = spelling_by_key(k["brand"]), spelling_by_key(b["brand"])
    b["brand_listing"] = b["brand"]

    def canon(name):
        key = norm_brand(name)
        return aliases[key] if key in aliases else spell.get(key, own.get(key, name))
    b["brand"] = [canon(v) for v in b["brand"]]
    b["product_name"] = [respell_brand_prefix(n, bl, br) for n, bl, br in zip(b["product_name"], b["brand_listing"], b["brand"])]

    unlabelled = b["Industry"].isna() | (b["Industry"].astype(str).str.strip() == "")
    summary[f"{lc}_unlabelled_dropped"] = int(unlabelled.sum())
    b = b[~unlabelled]
    if "is_lens" in b.columns:
        lens = b["is_lens"].fillna(False).astype(bool)
        summary[f"{lc}_lens_dropped"] = int(lens.sum())
        b = b[~lens]
    b = b.reset_index(drop=True)

    def key_of(brand, clean, names, size, unit, flag):
        return dedup_key(norm_brand(brand), english_name(clean), names, size, unit, flag)

    k_clean = k["product_name_clean"] if "product_name_clean" in k.columns else k["product_name"]
    index = {}
    for pos, (br, cl, sz, un, fl) in enumerate(zip(k["brand"], k_clean, k["size_std"], k["unit_std"], k["size_flag"])):
        key = key_of(br, cl, (br,), sz, un, fl)
        if key is not None:
            index.setdefault(key, []).append(pos)
    k_names, k_cleans = k["product_name"].tolist(), k_clean.tolist()
    by_size = {}
    for pos, (br, sz, un, fl) in enumerate(zip(k["brand"], k["size_std"], k["unit_std"], k["size_flag"])):
        size = _size_key(sz, fl)
        if size is not None:
            by_size.setdefault((norm_brand(br), size, un if isinstance(un, str) else ""), []).append(pos)
    k_brands = k["brand"].tolist()
    k_price = pd.to_numeric(k["sale_price_thb"], errors="coerce").tolist()
    b_price = pd.to_numeric(b["sale_price_thb"], errors="coerce").tolist()

    drop, pairs, extra, n_key_only, n_fuzzy = set(), [], {}, 0, 0
    k_store = k["retailer"].tolist() if "retailer" in k.columns else [KONVY] * len(k)
    # เลขเฉดอ่านจากชื่อเดิมบน Shopee (product_name_raw) - product_name ของร้าน Shopee เป็นชื่อที่สร้างใหม่ไว้แสดงในรายงาน
    b_names = b["product_name_raw"] if "product_name_raw" in b.columns else b["product_name"]
    rows = zip(b["brand"], b["brand_listing"], b_names, b["product_name_clean"], b["size_std"], b["unit_std"], b["size_flag"])
    for pos, (br, bl, name, cl, sz, un, fl) in enumerate(rows):
        key = key_of(br, cl, (br, bl), sz, un, fl)
        cands = index.get(key) if key is not None else None
        if not cands:
            # ชั้นที่ 2: ชื่อสะอาดไม่ตรงเป๊ะ เลือกแถว Konvy ขนาดเท่ากันที่คำซ้อนกันมากที่สุด
            size = _size_key(sz, fl)
            pool = by_size.get((norm_brand(br), size, un if isinstance(un, str) else "")) if size is not None else None
            mine = overlap_tokens(cl, (br, bl))
            bp, best, best_score = b_price[pos], None, 0.0
            for c in pool or []:
                score = names_overlap(mine, overlap_tokens(k_cleans[c], (k_brands[c], br, bl)))
                kp = k_price[c]
                if score is None or score <= best_score or not (kp and bp and kp > 0 and bp > 0) or max(kp, bp) / min(kp, bp) > FUZZY_PRICE_RATIO:
                    continue
                n_same = sum(k_cleans[x] == k_cleans[c] for x in pool)
                if same_variant(k_names[c], k_cleans[c], name, size, n_same, (br, bl)):
                    best, best_score = c, score
            if best is not None:
                drop.add(pos)
                n_fuzzy += 1
                row = b.iloc[pos]
                extra.setdefault(best, {"also_on": store, f"{lc}_price": bp, f"{lc}_url": row.get("product_url"),
                                        f"{lc}_product_id": row.get("product_id")})
                pairs.append({"store": store, "match": "overlap", "base_store": k_store[best], "brand": k_brands[best], "konvy_name": k_names[best],
                              f"{lc}_name": name, "size_std": size, "konvy_price": k_price[best], f"{lc}_price": bp, "n_variants": 1,
                              "jaccard": round(best_score, 3)})
            continue
        n_variants = len({k_names[c] for c in cands})
        matched = False
        for c in cands:
            kp, bp = k_price[c], b_price[pos]
            if kp and bp and kp > 0 and bp > 0 and max(kp, bp) / min(kp, bp) > MAX_PRICE_RATIO:
                continue
            if not same_variant(k_names[c], k_cleans[c], name, key[2], n_variants, (br, bl)):
                continue
            drop.add(pos)
            matched = True
            row = b.iloc[pos]
            extra.setdefault(c, {"also_on": store, f"{lc}_price": bp, f"{lc}_url": row.get("product_url"),
                                 f"{lc}_product_id": row.get("product_id")})
            pairs.append({"store": store, "match": "name", "base_store": k_store[c], "brand": k.iloc[c]["brand"], "konvy_name": k_names[c],
                          f"{lc}_name": name, "size_std": key[2], "konvy_price": kp, f"{lc}_price": bp, "n_variants": n_variants})
            break
        if not matched:
            n_key_only += 1
    for col in (f"{lc}_price", f"{lc}_url", f"{lc}_product_id"):
        k[col] = None
    if "also_on" not in k.columns:
        k["also_on"] = None
    for pos, vals in extra.items():
        prev = k.iloc[pos, k.columns.get_loc("also_on")]
        for col, v in vals.items():
            k.iloc[pos, k.columns.get_loc(col)] = v
        if isinstance(prev, str) and prev:
            k.iloc[pos, k.columns.get_loc("also_on")] = f"{prev}, {store}"
    kept = b.iloc[[i for i in range(len(b)) if i not in drop]]
    merged = pd.concat([k, kept], ignore_index=True, sort=False)
    merged["product_id"] = merged["product_id"].astype(str)
    dup = merged["product_id"].duplicated(keep=False) & (merged["retailer"] == store)
    if dup.any():
        merged.loc[dup, "product_id"] = id_prefix + merged.loc[dup, "product_id"]
    summary.update({f"{lc}_duplicates_merged": len(drop), f"{lc}_duplicates_by_overlap": n_fuzzy, f"{lc}_same_key_not_merged": n_key_only,
                    f"{lc}_rows_out": int(len(kept)), f"konvy_rows_also_on_{lc}": len(extra), "rows_out": int(len(merged)),
                    "brands_out": int(merged["brand"].nunique())})
    return merged, pd.DataFrame(pairs), summary


def main():
    ap = argparse.ArgumentParser(description="รวม konvy_product.csv + eveandboy_product.csv -> market_product.csv")
    ap.add_argument("--konvy", type=Path, default=KONVY_CSV)
    ap.add_argument("--eve", type=Path, default=EVE_CSV)
    ap.add_argument("--with-boots", action="store_true", help="เติมร้าน Boots ต่อจากตลาดที่รวมแล้ว (add_boots)")
    ap.add_argument("--boots", type=Path, default=BOOTS_CSV)
    ap.add_argument("--with-sasa", action="store_true", help="เติมร้าน Sasa (Shopee) ต่อท้ายตลาด - ต่อจาก Boots ถ้าสั่ง --with-boots ด้วย (add_sasa)")
    ap.add_argument("--sasa", type=Path, default=SASA_CSV)
    ap.add_argument("--out", type=Path, default=OUT_CSV)
    ap.add_argument("--keep-oos-brands", default="", help="แบรนด์ที่ไม่ตัดแถวสต็อกหมด คั่นด้วยจุลภาค (เช่น แบรนด์ลูกค้า)")
    ap.add_argument("--no-stock-filter", action="store_true", help="ไม่ตัดแถว stock<=0")
    ap.add_argument("--no-eve", action="store_true",
                    help="ตลาด Konvy ล้วน (ไม่รวมแถว Eve) - ใช้คู่กับ --out ไปไฟล์อื่น; ไฟล์คู่ (_pairs / _summary) เขียนข้าง --out")
    args = ap.parse_args()

    print("อ่านแคตตาล็อก ...")
    konvy = pd.read_csv(args.konvy, encoding="utf-8-sig", low_memory=False)
    # --no-eve: อ่านแค่หัวตาราง Eve (ไม่มีแถว) เพื่อให้ผลมีคอลัมน์ครบเท่าตลาดรวม
    eve = pd.read_csv(args.eve, encoding="utf-8-sig", low_memory=False, nrows=0 if args.no_eve else None)
    keep = [b.strip() for b in args.keep_oos_brands.split(",") if b.strip()]
    merged, pairs, summary = merge_catalogs(konvy, eve, keep_oos_brands=keep, stock_filter=not args.no_stock_filter,
                                            include_eve=not args.no_eve)
    # ไฟล์คู่ไปข้าง --out เสมอเมื่อไม่ใช่ที่อยู่ปกติ - ทดลองไฟล์อื่นต้องไม่ทับ market_product_pairs.csv / market_product_summary.json จริง
    pairs_path, summary_path = (PAIRS_CSV, SUMMARY_JSON) if args.out == OUT_CSV else (
        args.out.with_name(args.out.stem + "_pairs.csv"), args.out.with_name(args.out.stem + "_summary.json"))
    if args.with_boots:
        boots = pd.read_csv(args.boots, encoding="utf-8-sig", low_memory=False)
        merged, boots_pairs, boots_summary = add_boots(merged, boots)
        pairs = pd.concat([pairs, boots_pairs], ignore_index=True, sort=False)
        summary.update(boots_summary)
    if args.with_sasa:
        sasa = pd.read_csv(args.sasa, encoding="utf-8-sig", low_memory=False)
        merged, sasa_pairs, sasa_summary = add_sasa(merged, sasa)
        pairs = pd.concat([pairs, sasa_pairs], ignore_index=True, sort=False)
        summary.update(sasa_summary)
    merged.to_csv(args.out, index=False, encoding="utf-8-sig")
    pairs.to_csv(pairs_path, index=False, encoding="utf-8-sig")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"บันทึก {args.out.name}: {len(merged)} แถว")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
