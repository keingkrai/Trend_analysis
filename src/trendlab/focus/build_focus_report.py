# -*- coding: utf-8 -*-
"""㉔ รายงานเจาะเรื่อง - PDF (อังกฤษ + ไทย) + PowerPoint แก้ไขได้ จาก focus_result.json ของ focus.py

🆕 (2026-11-30 เจ้าของงานขอ) ใช้ระบบรายงานเดิมของ ⑯: style.css + Chromium พิมพ์ PDF (render.html_to_pdf) + pptx_export
(กราฟพยากรณ์ = กราฟ PowerPoint จริง แก้ข้อมูลได้ ; ตาราง = ตาราง PowerPoint จริง)
9-10 หน้า: ปก · สรุป · เทรนด์ · หัวข้อย่อย · โพสต์พูดเรื่องอะไร · คอมเมนต์ (เฉพาะประเภทที่มีกลุ่ม 3 คอลัมน์ต่อหน้า)
· สินค้าในตลาด (การ์ด 8 ชิ้นมีรูป Konvy) · สินค้าเพิ่มเติม + ชื่อที่เพิ่งจด อย. · วิธีคิด
ไม่เรียก LLM ไม่ใช้ quota - ข้อความทุกอย่างมาจาก focus_result.json หรือประโยคแม่แบบที่เติมตัวเลข

ผลในโฟลเดอร์รอบ: focus_report.pdf / focus_report_TH.pdf (+ .pptx ชื่อเดียวกัน)
รัน (จากโฟลเดอร์ main):
  python -m trendlab.focus.build_focus_report --run focus_pilot_sunscreen
  python -m trendlab.focus.build_focus_report --run focus_pilot_sunscreen --no-pptx --lang th --keep-html
"""
from __future__ import annotations
from trendlab.core import artifacts  # noqa: E402

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from trendlab.core.paths import PACKAGE_DIR, PROJECT_ROOT, RUNS_DIR  # noqa: E402

from markupsafe import Markup

MAIN_DIR = PROJECT_ROOT
REPORT_DIR = PACKAGE_DIR / "reports"

CHART_STYLE = "level"       # 🆕 (2026-12-02 ตัวอย่าง) "level" = แท่งระดับการค้นหา + เส้น % ; "growth" = แบบเดิม (แท่ง % + เส้น CAGR)
SHOW_CONFIDENCE = False     # 🆕 (2026-12-02) กล่อง "ความน่าเชื่อถือ" หน้าสรุป ปิดไว้ตามที่เจ้าของงานสั่ง
SHOW_COMMENT_PAGES = False  # 🆕 (2026-12-01) หน้า "คอมเมนต์พูดอะไร" ปิดไว้ตามที่เจ้าของงานสั่ง
PDF_FILES = {"en": artifacts.FOCUS_REPORT_PDF, "th": artifacts.FOCUS_REPORT_PDF_TH}
MAX_GROWTH_SHOWN = 1000
# อีโมจิหลายตัวไม่มีในฟอนต์รายงาน (กลายเป็นกล่อง □ ใน PDF / PPTX) - ตัดออกจากข้อความตัวอย่าง ; "@ชื่อ: " = ตอบกลับคนอื่น
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]+")
REPLY_TO = re.compile(r"^@[^:：]{1,40}[:：]\s*")
GENERIC_TAGS = {"#ป้ายยากับlemon8", "#lemon8ไดอารี่", "#รีวิวบิวตี้", "#howtobeauty"}
MONTHS = {"en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
          "th": ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]}

T = {
    "en": {
        "title": "Focus report: {topic}", "kicker": "Focus report · Thailand", "cover_sub": "What Thai people say, where the trend is going",
        "cover_sources": "Google Trends Thailand to {end} · Lemon8: {posts:,} posts, {comments:,} comments · Thai FDA · Konvy",
        "copyright": "Copyright © {year} {company}. All rights reserved.",
        "h_summary": "Summary", "conf_label": "Confidence", "conf": {"high": "High", "medium": "Medium", "low": "Low"},
        "k_past": "Thai searches, last 12 months vs 12 before", "k_y1": "Expected Thai searches, year 1 (80% range {lo} to {hi})",
        "k_posts": "Lemon8 posts about the topic", "k_comments": "Lemon8 comments read", "k_fda": "Thai FDA notifications, last 12 months ({g} vs year before)",
        "k_konvy": "Products at Konvy ({b:,} brands)",
        "src_llm": "Summary text written by AI from the numbers in this report; every number was checked against the data.",
        "src_numbers": "Summary text built from the numbers only (the AI text did not pass the number check).",
        "h_trend": "Trend: {topic}", "chart_title": "Thai searches: actual change per year, then the forecast",
        "lg_actual": "Actual change vs year before", "lg_yoy": "Forecast: change vs year before", "lg_cagr": "Forecast: average growth per year",
        "chart_title_level": "Thai search level per year (Google Trends index, not number of searches), then the forecast",
        "lg_lv_actual": "Actual level", "lg_lv_fc": "Forecast level", "lg_lv_range": "Forecast range (80%)", "lg_lv_pct": "% change vs year before",
        "no_chart": "Not enough Thai search data for a forecast",
        "trend_text": "Expected Thai searches vs the last 12 months: year 1 {y1} (80% of past results fell between {lo} and {hi}), year 3 {y3}, year 5 {y5}. "
                      "Years 3-5 have wide ranges (±40-60%): read them as a direction.",
        "season_title": "When Thais search for it (vs the yearly average)", "season_none": "Not enough data for a yearly pattern.",
        "season_clear": "Usually highest in {peaks} (peak repeated in {rep} years), lowest in {lows}.",
        "season_weak": "No clear yearly peak.",
        "market_title": "Market", "m_more": "Products and brands: see the page \"Products on the market\".", "m_fda": "Thai FDA notifications with the topic in the product name: {n:,} in the last 12 months ({g} vs the year before).",
        "m_konvy": "Konvy: {n:,} products from {b:,} brands carry the topic in their name.",
        "m_gap": "Possible gaps (searches rising, few Konvy products): {names}.",
        "h_sub": "Sub-topics: what is rising and what is not",
        "c_topic": "Topic", "c_past": "Searches, last 12 months", "c_y1": "Expected year 1", "c_l8": "Lemon8 posts", "c_fda": "FDA 12 months",
        "c_konvy": "Konvy products", "c_note": "Note",
        "t_gap": "Market gap", "t_thin": "Little search data", "t_new": "From near zero", "new": "New",
        "sub_note": "Searches = Google Trends Thailand. Expected year 1 = Thai model, % vs the last 12 months (80% range). Lemon8 / FDA / Konvy = posts or products "
                    "whose text carries the sub-topic words. Market gap = searches rising in the top half of sub-topics but Konvy products in the bottom quarter (or under 10), "
                    "with at least 5 FDA notifications and 5 Lemon8 posts. Sales are not used.",
        "h_posts": "What social media is talking about", "posts_src": "Source: Lemon8", "posts_n": "{n} posts · ♥ {likes:,}", "tags_title": "Most used hashtags (posts)",
        "h_comments": "What comments say: problems, wants, questions", "h_comments2": "What comments say: praise, tips, brands",
        "k_pain": "Problems / complaints", "k_want": "Wants / looking for", "k_question": "Questions", "k_praise": "Praise", "k_tip": "Tips",
        "k_brand": "Brands named in comments", "comments_n": "{n} comments · {p} people", "h_comments_x": "What comments say: {kinds}",
        "ks": {"pain": "problems", "want": "wants", "question": "questions", "praise": "praise", "tip": "tips", "brand": "brands"},
        "c_missing": "No comment group on: {kinds} (a group needs at least 3 comments about the same thing).",
        "brand_note": "Number of comments naming the brand (as Thai users wrote it).", "none": "Not enough comments on this.",
        "h_method": "How this report was made",
        "m1": ("Where the data comes from", "Google Trends Thailand (monthly, to {end}) for the topic and each sub-topic; Lemon8: the site's search pages and hashtag pages "
               "(last {days} days) for {k} words ({words}) plus our saved feeds, the {d} most-liked posts opened in full, comments of the {c} most-commented posts; "
               "Thai FDA notifications (to {fda}); Konvy product list."),
        "m2": ("Sub-topics", "AI proposed sub-topics from Google's related searches in Thailand and our Thai beauty dictionary. A sub-topic with no Thai search data "
               "and fewer than 2 Lemon8 posts was dropped{dropped}."),
        "m3": ("Forecast", "The Thai model (the same as the Thailand trend report) gives the expected change of Thai searches in years 1-5 vs the last 12 months, "
               "with the range where 80% of past results fell. Searches that grew more than 1,000% started from almost zero and are shown as \"New\"."),
        "m4": ("Posts and comments", "AI grouped the posts and comments, but every group must point to at least 3 real posts or comments (checked in code); the quotes "
               "shown are the real text. Comments by the post author and by shops were removed. Lemon8 search pages sort by relevance, so older posts are included."),
        "m5": ("Market", "FDA and Konvy counts = products whose name contains the topic and sub-topic words. A market gap is a code rule (see the sub-topic page), "
               "not an AI opinion. Konvy sales only set the order of the product pages."),
        "m6": ("Limits", "Lemon8 shows what its own users post, not all Thai consumers. Thin Google data makes forecasts unstable. Counting by words in product names misses "
               "products named differently. Built {built}."),
        "h_products": "Products on the market: {topic}", "h_products2": "More products, and names just notified to the Thai FDA",
        "p_overview": "At Konvy", "p_by_cat": "Products by category", "p_brands": "Brands with the most products",
        "ov_n": "{n:,} products from {b:,} brands carry the topic in their name.",
        "ov_price": "Median price ฿{m:,} (half between ฿{lo:,} and ฿{hi:,}).",
        "ov_sort_sales": "Shown best-selling first (Konvy sold count).", "ov_sort_rev": "Shown most-reviewed first.",
        "ov_l8": "● Lemon8: n = the brand is named in n Lemon8 posts or comments of this report.",
        "p_sold": "{s:,} sold", "p_rev": "{r:,} reviews", "p_l8": "● Lemon8: {n}",
        "p_note": "Products = Konvy items whose name contains the topic words (same rule as the market count). Pictures and prices from Konvy when the list was collected.",
        "pc_name": "Product", "pc_brand": "Brand", "pc_cat": "Category", "pc_price": "Price (฿)", "pc_sold": "Sold", "pc_sub": "Sub-topic",
        "p_fda": "Latest Thai FDA notifications with the topic in the name", "none_p": "No more products.",
        "p_note2": "Table = the next products by the same order as the previous page; the full list is in the Excel file (sheet \"สินค้าที่เกี่ยวข้อง (Konvy)\"). "
                   "FDA names = newest notifications; a new notification often means a product coming to market.",
        "why_gt_ok": "Enough Thai Google search data for the model", "why_gt_thin": "Little Thai Google search data: the forecast is weak",
        "why_posts": "{n:,} Lemon8 posts about the topic", "why_comments": "{n:,} comments used", "why_subs": "{n} sub-topics with data", "few": " (few)",
    },
    "th": {
        "title": "รายงานเจาะเรื่อง: {topic}", "kicker": "รายงานเจาะเรื่อง · ประเทศไทย", "cover_sub": "คนไทยพูดถึงอะไร และเทรนด์กำลังไปทางไหน",
        "cover_sources": "Google Trends ไทย ถึง {end} · Lemon8: {posts:,} โพสต์ {comments:,} คอมเมนต์ · อย. · Konvy",
        "copyright": "Copyright © {year} {company} สงวนลิขสิทธิ์",
        "h_summary": "สรุป", "conf_label": "ความน่าเชื่อถือ", "conf": {"high": "สูง", "medium": "กลาง", "low": "ต่ำ"},
        "k_past": "การค้นหาในไทย 12 เดือนที่ผ่านมา เทียบ 12 เดือนก่อนหน้า", "k_y1": "คาดการค้นหาในไทย ปีที่ 1 (ช่วง 80%: {lo} ถึง {hi})",
        "k_posts": "โพสต์ Lemon8 ที่พูดเรื่องนี้", "k_comments": "คอมเมนต์ Lemon8 ที่อ่าน", "k_fda": "การจดแจ้ง อย. 12 เดือนล่าสุด ({g} เทียบปีก่อน)",
        "k_konvy": "สินค้าใน Konvy ({b:,} แบรนด์)",
        "src_llm": "ข้อความสรุปเขียนโดย AI จากตัวเลขในรายงานนี้ และตรวจตัวเลขทุกตัวกับข้อมูลแล้ว",
        "src_numbers": "ข้อความสรุปสร้างจากตัวเลขล้วน (ข้อความจาก AI ไม่ผ่านการตรวจตัวเลข)",
        "h_trend": "เทรนด์: {topic}", "chart_title": "การค้นหาในไทย: การเปลี่ยนแปลงจริงรายปี ต่อด้วยค่าคาดการณ์",
        "lg_actual": "ข้อมูลจริง เทียบปีก่อน", "lg_yoy": "คาดการณ์ เทียบปีก่อน", "lg_cagr": "คาดการณ์ โตเฉลี่ยต่อปี",
        "chart_title_level": "ระดับการค้นหาในไทยรายปี (ดัชนี Google Trends ไม่ใช่จำนวนครั้ง) ต่อด้วยค่าคาดการณ์",
        "lg_lv_actual": "ระดับจริง", "lg_lv_fc": "ระดับที่คาด", "lg_lv_range": "ช่วงคาดการณ์ (80%)", "lg_lv_pct": "% เปลี่ยนจากปีก่อน",
        "no_chart": "ข้อมูลการค้นหาในไทยไม่พอสำหรับคาดการณ์",
        "trend_text": "คาดการค้นหาในไทยเทียบ 12 เดือนล่าสุด: ปีที่ 1 {y1} (ผลจริงในอดีต 80% อยู่ระหว่าง {lo} ถึง {hi}) ปีที่ 3 {y3} ปีที่ 5 {y5} "
                      "ปีที่ 3-5 ช่วงกว้าง (±40-60%) ใช้ดูทิศทางมากกว่าตัวเลขตรงๆ",
        "season_title": "คนไทยค้นเรื่องนี้ช่วงไหน (เทียบค่าเฉลี่ยทั้งปี)", "season_none": "ข้อมูลไม่พอดูรูปแบบตลอดปี",
        "season_clear": "มักค้นมากที่สุดเดือน {peaks} (ซ้ำ {rep} ปี) น้อยที่สุดเดือน {lows}",
        "season_weak": "ไม่มีช่วงพีกที่ชัดในแต่ละปี",
        "market_title": "ตลาด", "m_more": "รายชื่อสินค้าและแบรนด์ ดูหน้า \"สินค้าในตลาด\"", "m_fda": "การจดแจ้ง อย. ที่ชื่อสินค้ามีคำของเรื่องนี้: {n:,} รายการใน 12 เดือนล่าสุด ({g} เทียบปีก่อน)",
        "m_konvy": "Konvy: สินค้าที่ชื่อมีคำของเรื่องนี้ {n:,} ชิ้น จาก {b:,} แบรนด์",
        "m_gap": "ช่องว่างที่น่าดู (คนค้นมากขึ้น แต่สินค้าใน Konvy ยังน้อย): {names}",
        "h_sub": "หัวข้อย่อย: อะไรกำลังขึ้น อะไรไม่ขึ้น",
        "c_topic": "หัวข้อ", "c_past": "การค้นหา 12 เดือนที่ผ่านมา", "c_y1": "คาดปีที่ 1", "c_l8": "โพสต์ Lemon8", "c_fda": "อย. 12 เดือน",
        "c_konvy": "สินค้า Konvy", "c_note": "หมายเหตุ",
        "t_gap": "ช่องว่างตลาด", "t_thin": "ข้อมูลค้นหาน้อย", "t_new": "เพิ่งเริ่มมีคนค้น", "new": "ใหม่",
        "sub_note": "การค้นหา = Google Trends ไทย · คาดปีที่ 1 = โมเดลไทย % เทียบ 12 เดือนล่าสุด (ช่วง 80%) · Lemon8 / อย. / Konvy = โพสต์หรือสินค้าที่ข้อความมีคำของหัวข้อย่อย · "
                    "ช่องว่างตลาด = การค้นหาโตอยู่ครึ่งบนของหัวข้อย่อย แต่สินค้า Konvy อยู่ 1/4 ล่าง (หรือไม่ถึง 10 ชิ้น) และมีการจด อย. อย่างน้อย 5 รายการ กับโพสต์ Lemon8 อย่างน้อย 5 โพสต์ · ไม่ใช้ยอดขาย",
        "h_posts": "Social media กำลังพูดถึงอะไร", "posts_src": "ที่มา: Lemon8", "posts_n": "{n} โพสต์ · ♥ {likes:,}", "tags_title": "แฮชแท็กที่ใช้บ่อย (โพสต์)",
        "h_comments": "คอมเมนต์พูดอะไร: ปัญหา · อยากได้ · คำถาม", "h_comments2": "คอมเมนต์พูดอะไร: ชม · แนะนำ · แบรนด์",
        "k_pain": "ปัญหา / ที่บ่น", "k_want": "อยากได้ / ถามหา", "k_question": "คำถาม", "k_praise": "ชม / ใช้แล้วชอบ", "k_tip": "แนะนำ / เคล็ดลับ",
        "k_brand": "แบรนด์ที่ถูกพูดถึงในคอมเมนต์", "comments_n": "{n} คอมเมนต์ · {p} คน", "h_comments_x": "คอมเมนต์พูดอะไร: {kinds}",
        "ks": {"pain": "ปัญหา", "want": "อยากได้", "question": "คำถาม", "praise": "ชม", "tip": "แนะนำ", "brand": "แบรนด์"},
        "c_missing": "ไม่พบกลุ่มคอมเมนต์เรื่อง: {kinds} (กลุ่มหนึ่งต้องมีอย่างน้อย 3 คอมเมนต์ที่พูดเรื่องเดียวกัน)",
        "brand_note": "จำนวนคอมเมนต์ที่เอ่ยชื่อแบรนด์ (ตามที่ผู้ใช้เขียน)", "none": "คอมเมนต์เรื่องนี้ยังไม่พอ",
        "h_method": "รายงานนี้ทำอย่างไร",
        "m1": ("ข้อมูลมาจากไหน", "Google Trends ไทย (รายเดือน ถึง {end}) ของเรื่องหลักและหัวข้อย่อยแต่ละตัว · Lemon8: หน้าค้นหาและหน้าแฮชแท็ก ({days} วันล่าสุด) "
               "ของ {k} คำ ({words}) รวมกับฟีดที่เก็บไว้ เปิดอ่านเต็ม {d} โพสต์ที่ไลก์สูงสุด และคอมเมนต์ของ {c} โพสต์ที่คอมเมนต์เยอะสุด · การจดแจ้ง อย. (ถึง {fda}) · รายการสินค้า Konvy"),
        "m2": ("หัวข้อย่อย", "AI เสนอหัวข้อย่อยจากคำค้นที่เกี่ยวข้องของ Google ไทย และพจนานุกรมความงามไทยของเรา หัวข้อที่ไม่มีข้อมูลการค้นหาในไทย "
               "และมีโพสต์ Lemon8 ไม่ถึง 2 โพสต์ถูกตัดออก{dropped}"),
        "m3": ("คาดการณ์", "โมเดลไทย (ตัวเดียวกับรายงานเทรนด์ประเทศไทย) คาดการเปลี่ยนแปลงของการค้นหาในไทยปีที่ 1-5 เทียบ 12 เดือนล่าสุด "
               "พร้อมช่วงที่ผลจริงในอดีต 80% ตกอยู่ · การค้นหาที่โตเกิน 1,000% เริ่มจากแทบไม่มีคนค้น จึงแสดงเป็น \"ใหม่\""),
        "m4": ("โพสต์และคอมเมนต์", "AI จัดกลุ่มโพสต์และคอมเมนต์ แต่ทุกกลุ่มต้องชี้ไปที่โพสต์หรือคอมเมนต์จริงอย่างน้อย 3 รายการ (โค้ดตรวจ) ข้อความตัวอย่างที่แสดง "
               "เป็นข้อความจริง ตัดคอมเมนต์ของเจ้าของโพสต์และร้านค้าออก · หน้าค้นหาของ Lemon8 เรียงตามความเกี่ยวข้อง จึงมีโพสต์เก่าปน"),
        "m5": ("ตลาด", "ตัวเลข อย. และ Konvy = สินค้าที่ชื่อมีคำของเรื่องหลักและหัวข้อย่อย · ช่องว่างตลาดเป็นกฎในโค้ด (ดูหน้าหัวข้อย่อย) ไม่ใช่ความเห็นของ AI · "
               "ยอดขาย Konvy ใช้แค่เรียงลำดับในหน้าสินค้า"),
        "m6": ("ข้อจำกัด", "Lemon8 บอกสิ่งที่ผู้ใช้ Lemon8 โพสต์ ไม่ใช่ผู้บริโภคไทยทุกคน · ข้อมูล Google น้อยทำให้คาดการณ์ไม่นิ่ง · การนับจากคำในชื่อสินค้า "
               "ไม่เจอสินค้าที่ตั้งชื่อต่างไป · สร้างเมื่อ {built}"),
        "h_products": "สินค้าในตลาด: {topic}", "h_products2": "สินค้าเพิ่มเติม และชื่อที่เพิ่งจดแจ้ง อย.",
        "p_overview": "ใน Konvy", "p_by_cat": "จำนวนสินค้าตามหมวด", "p_brands": "แบรนด์ที่มีสินค้ามากที่สุด",
        "ov_n": "สินค้าที่ชื่อมีคำของเรื่องนี้ {n:,} ชิ้น จาก {b:,} แบรนด์",
        "ov_price": "ราคากลาง ฿{m:,} (ครึ่งหนึ่งอยู่ระหว่าง ฿{lo:,} ถึง ฿{hi:,})",
        "ov_sort_sales": "เรียงจากขายดีที่สุด (ยอดขายใน Konvy)", "ov_sort_rev": "เรียงจากรีวิวมากที่สุด",
        "ov_l8": "● Lemon8: n = แบรนด์นี้ถูกเอ่ยชื่อใน n โพสต์หรือคอมเมนต์ Lemon8 ของรายงานนี้",
        "p_sold": "ขายแล้ว {s:,}", "p_rev": "รีวิว {r:,}", "p_l8": "● Lemon8: {n}",
        "p_note": "สินค้า = รายการใน Konvy ที่ชื่อมีคำของเรื่องนี้ (กฎเดียวกับตัวเลขตลาด) · รูปและราคาจาก Konvy ตอนเก็บรายการสินค้า",
        "pc_name": "สินค้า", "pc_brand": "แบรนด์", "pc_cat": "หมวด", "pc_price": "ราคา (฿)", "pc_sold": "ขายแล้ว", "pc_sub": "หัวข้อย่อย",
        "p_fda": "ชื่อเครื่องสำอางที่จดแจ้ง อย. ล่าสุด (มีคำของเรื่องนี้)", "none_p": "ไม่มีสินค้าเพิ่ม",
        "p_note2": "ตาราง = สินค้าลำดับถัดไปจากหน้าก่อน (เรียงแบบเดียวกัน) รายการเต็มอยู่ใน Excel ชีต \"สินค้าที่เกี่ยวข้อง (Konvy)\" · "
                   "ชื่อ อย. = การจดแจ้งใหม่ล่าสุด ซึ่งมักเป็นสินค้าที่กำลังจะออกขาย",
        "why_gt_ok": "มีข้อมูลการค้นหา Google ไทยพอสำหรับโมเดล", "why_gt_thin": "ข้อมูลการค้นหา Google ไทยน้อย คาดการณ์ไม่นิ่ง",
        "why_posts": "โพสต์ Lemon8 ที่พูดเรื่องนี้ {n:,} โพสต์", "why_comments": "คอมเมนต์ที่ใช้ได้ {n:,} รายการ", "why_subs": "หัวข้อย่อยที่มีข้อมูล {n} หัวข้อ",
        "few": " (น้อย)",
    },
}


def pct(v, signed=True):
    if v is None:
        return "–"
    return "0%" if round(v) == 0 else (f"{v:+,.0f}%" if signed else f"{v:,.0f}%")   # ไม่ใช่ "+0%"


def cls(v):
    return "na" if v is None else "up" if v > 10 else "dn" if v < -10 else ""


def _cagr(cum, years):
    return None if cum is None or 1 + cum / 100 <= 0 else ((1 + cum / 100) ** (1 / years) - 1) * 100


def _yoy(cums):
    out, prev = [], 0.0
    for c in cums:
        out.append(None if c is None or prev is None or 1 + prev / 100 <= 0 else ((1 + c / 100) / (1 + prev / 100) - 1) * 100)
        prev = c
    return out


def chart(result, lang):
    from trendlab.reports.shared.charts import actual_yoy, growth_chart_svg
    m = result["main"]
    cums = [m.get(f"y{h}_pct") for h in range(1, 6)]
    if all(c is None for c in cums):
        return None
    s = result["series"].get("main") or {}
    if CHART_STYLE == "level" and s:
        from trendlab.reports.shared.charts import level_chart_svg
        svg = level_chart_svg(list(s), list(s.values()), cums, [m.get(f"y{h}_low_pct") for h in range(1, 6)],
                              [m.get(f"y{h}_high_pct") for h in range(1, 6)], width_px=560, height_px=300, lang=lang)
        return Markup(svg) if svg else None
    actual = actual_yoy({"months": list(s), "values": list(s.values())}) if s else None
    svg = growth_chart_svg([_cagr(c, i + 1) for i, c in enumerate(cums)], _yoy(cums), width_px=560, height_px=300, lang=lang, actual=actual)
    return Markup(svg) if svg else None


def thumb(url: str, cache_dir: Path | None) -> str:
    """รูปสินค้า Konvy -> data URI PNG (PowerPoint ไม่รับ .webp) ; เก็บไว้ใน <รอบ>/_img/ ; โหลดไม่ได้ = ไม่มีรูป"""
    if not url or cache_dir is None:
        return ""
    import base64
    import hashlib
    import io
    import urllib.request
    p = cache_dir / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".png")
    if not p.exists():
        try:
            from PIL import Image
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                im = Image.open(io.BytesIO(r.read())).convert("RGBA")
            im.thumbnail((220, 220))
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[3])
            cache_dir.mkdir(parents=True, exist_ok=True)
            bg.save(p, "PNG", optimize=True)
        except Exception as e:   # noqa: BLE001 - รูปเป็นของเสริม
            print(f"  ⚠️ โหลดรูปสินค้าไม่ได้: {url[:70]} ({type(e).__name__})")
            return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


N_CARDS = 8


def products_view(result, lang, img_dir) -> dict | None:
    t, pr = T[lang], result.get("products") or {}
    if not pr or (not pr.get("n") and not pr.get("fda_recent")):
        return None
    items = pr.get("items") or []
    money = lambda v: "–" if v is None else f"฿{v:,}"   # noqa: E731
    cards = []
    for p in items[:N_CARDS]:
        meta = [t["p_sold"].format(s=p["sold"])] if pr.get("has_sales") else []
        if p.get("reviews"):
            meta.append(t["p_rev"].format(r=p["reviews"]))
        if p.get("rating"):
            meta.append(f"★{p['rating']:.1f}")
        cards.append({"brand": p["brand"], "name": p["name"], "price": money(p["price"]), "meta": " · ".join(meta),
                      "img": thumb(p.get("image"), img_dir),
                      "l8": t["p_l8"].format(n=p["lemon8_mentions"]) if p.get("lemon8_mentions") else ""})
    ov = [t["ov_n"].format(n=pr.get("n", 0), b=pr.get("brands", 0))]
    if pr.get("price"):
        ov.append(t["ov_price"].format(m=pr["price"]["median"], lo=pr["price"]["p25"], hi=pr["price"]["p75"]))
    ov.append(t["ov_sort_sales"] if pr.get("has_sales") else t["ov_sort_rev"])
    if any(b.get("lemon8_mentions") for b in (pr.get("top_brands") or []) + items[:N_CARDS]):
        ov.append(t["ov_l8"])
    cats = pr.get("by_category") or []
    top_c = max((c["n"] for c in cats), default=1)
    brs = pr.get("top_brands") or []
    top_b = max((b["n"] for b in brs), default=1)
    rows = [{"name": p["name"], "brand": p["brand"], "cat": p.get("sub_category") or p.get("category") or "", "price": f"{p['price']:,}" if p["price"] is not None else "–",
             "sold": f"{p['sold']:,}" if pr.get("has_sales") else "–", "subs": ", ".join(p.get("subtopics") or []) or "–"} for p in items[N_CARDS:]]
    return {"cards": cards, "overview": ov, "note": t["p_note"],
            "cats": [{"name": c["category"], "n": c["n"], "w": round(c["n"] / top_c * 100, 1)} for c in cats],
            "brands": [{"name": b["brand"], "n": b["n"], "l8": b.get("lemon8_mentions", 0) > 0, "w": round(b["n"] / top_b * 100, 1)} for b in brs],
            "rows": rows, "fda": [{"name": f["name"], "month": f["month"]} for f in pr.get("fda_recent") or []]}


def view(result, lang, img_dir: Path | None = None) -> dict:
    t, m, tk, meta = T[lang], result["main"], result["talk"], result["meta"]
    name = (lambda r: r["name_th"]) if lang == "th" else (lambda r: r["name_en"])
    alt = (lambda r: r["name_en"]) if lang == "th" else (lambda r: r["name_th"])
    built = datetime.fromisoformat(meta["built"])
    s = result["summary"][lang]
    conf = result["confidence"]
    few = t["few"]
    why = [t["why_gt_ok"] if m.get("has_google") and not m.get("thin") else t["why_gt_thin"],
           t["why_posts"].format(n=tk["posts_relevant"]) + ("" if tk["posts_relevant"] >= 30 else few),
           t["why_comments"].format(n=tk["comments_used"]) + ("" if tk["comments_used"] >= 100 else few),
           t["why_subs"].format(n=len(result["subtopics"]))]

    kpis = [{"value": pct(m.get("search_growth_12m_pct")), "label": t["k_past"], "cls": cls(m.get("search_growth_12m_pct"))},
            {"value": pct(m.get("y1_pct")), "label": t["k_y1"].format(lo=pct(m.get("y1_low_pct")), hi=pct(m.get("y1_high_pct"))), "cls": cls(m.get("y1_pct"))},
            {"value": f"{tk['posts_relevant']:,}", "label": t["k_posts"], "cls": ""},
            {"value": f"{tk['comments_used']:,}", "label": t["k_comments"], "cls": ""},
            {"value": f"{m.get('fda_last12', 0):,}", "label": t["k_fda"].format(g=pct(m.get("fda_growth_pct"))), "cls": ""},
            {"value": f"{m.get('konvy_products', 0):,}", "label": t["k_konvy"].format(b=m.get("konvy_brands", 0)), "cls": ""}]

    season = None
    if m.get("month_pct"):
        mp = m["month_pct"]
        top = max(100 + x for x in mp) or 1
        bars = [{"h": round(max(4, (100 + x) / top * 100), 1), "label": MONTHS[lang][i],
                 "cls": "pk" if (i + 1) in (m.get("peak_months") or []) and m.get("season") == "clear"
                 else "lo" if (i + 1) in (m.get("low_months") or []) and m.get("season") == "clear" else ""} for i, x in enumerate(mp)]
        cap = (t["season_clear"].format(peaks=", ".join(MONTHS[lang][x - 1] for x in m["peak_months"]),
                                        lows=", ".join(MONTHS[lang][x - 1] for x in m["low_months"]),
                                        rep=str(m.get("peak_repeated", "")).replace(" of ", "/"))
               if m.get("season") == "clear" else t["season_weak"])
        season = {"bars": bars, "caption": cap}

    gaps = [r for r in result["subtopics"] if r.get("gap")]
    market_lines = [t["m_fda"].format(n=m.get("fda_last12", 0), g=pct(m.get("fda_growth_pct"))),
                    t["m_konvy"].format(n=m.get("konvy_products", 0), b=m.get("konvy_brands", 0))]
    if gaps:
        market_lines.append(t["m_gap"].format(names=", ".join(f"{name(r)} ({r['konvy_products']})" for r in gaps)))

    def row(r, is_main=False):
        past = r.get("search_growth_12m_pct")
        tags = []
        if r.get("gap"):
            tags.append({"cls": "gap", "text": t["t_gap"]})
        if past is not None and past > MAX_GROWTH_SHOWN:
            tags.append({"cls": "new", "text": t["t_new"]})
        if r.get("thin") or r.get("y1_pct") is None:
            tags.append({"cls": "thin", "text": t["t_thin"]})
        y1 = r.get("y1_pct")
        return {"is_main": is_main, "name": name(r), "alt": alt(r) if alt(r) != name(r) else "",
                "past": t["new"] if past is not None and past > MAX_GROWTH_SHOWN else pct(past), "past_cls": cls(past) if (past or 0) <= MAX_GROWTH_SHOWN else "up",
                "y1": pct(y1), "y1_cls": cls(y1),
                "rng": f"({pct(r.get('y1_low_pct'))}..{pct(r.get('y1_high_pct'))})" if y1 is not None and not is_main else "",
                "l8": f"{r.get('lemon8_posts', 0):,}", "fda": f"{r.get('fda_last12', 0):,}", "konvy": f"{r.get('konvy_products', 0):,}", "tags": tags}

    def clip(x, n):
        x = EMOJI.sub("", str(x or ""))
        x = REPLY_TO.sub("", " ".join(x.split()))
        return x if len(x) <= n else x[:n - 1] + "…"

    pg = tk["post_groups"][:9]
    post_groups = [{"label": g["label_th"] if lang == "th" else g["label_en"], "count_text": t["posts_n"].format(n=g["n"], likes=g["likes"]),
                    "examples": [{"text": clip(e["title"], 80), "likes": e["likes"]} for e in g["examples"][:3]]} for g in pg]
    cg = {}
    for kind in ("pain", "want", "question", "praise", "tip"):
        gs = [g for g in tk["comment_groups"] if g["kind"] == kind][:4]
        nq = 2 if len(gs) <= 3 else 1
        cg[kind] = [{"label": g["label_th"] if lang == "th" else g["label_en"], "count_text": t["comments_n"].format(n=g["n"], p=g["people"]),
                     "quotes": [{"text": "“" + clip(q, 120 if nq == 1 else 95) + "”", "likes": None} for q in g["examples"][:nq]]} for g in gs]
    brands = [g for g in tk["comment_groups"] if g["kind"] == "brand"][:14]
    # หน้าคอมเมนต์: แสดงเฉพาะประเภทที่มีกลุ่ม (เดิมคอลัมน์ว่างกิน 2/3 หน้า) - 3 คอลัมน์ต่อหน้า
    cols = [{"kind": k, "groups": cg[k]} for k in ("pain", "want", "question", "praise", "tip") if cg[k]]
    if brands:
        cols.append({"kind": "brand", "groups": []})
    # 🆕 (2026-12-01) เจ้าของงานสั่งเอาหน้า "คอมเมนต์พูดอะไร" ออกจากสไลด์ (ข้อมูลคอมเมนต์ยังอยู่ใน focus.xlsx / focus_result.json)
    comment_pages = [] if not SHOW_COMMENT_PAGES else [{"cols": cols[i:i + 3], "title": t["h_comments_x"].format(kinds=" · ".join(t["ks"][c["kind"]] for c in cols[i:i + 3]))}
                     for i in range(0, len(cols), 3)] or [{"cols": [], "title": t["h_comments_x"].format(kinds="–")}]
    missing = [t["ks"][k] for k in ("pain", "want", "question", "praise", "tip") if not cg[k]]
    comment_missing = t["c_missing"].format(kinds=", ".join(missing)) if missing and cols else ""
    top_b = max((g["n"] for g in brands), default=1)
    dropped = result.get("dropped") or []
    dropped_txt = (": " + ", ".join(name(d) for d in dropped)) if dropped else ""
    l8kw = meta.get("lemon8_keywords") or []
    fda_end = m.get("fda_end") or "–"
    method = [(t["m1"][0], t["m1"][1].format(end=meta.get("data_end") or "–", days=90, k=len(l8kw), words=", ".join(l8kw), d=tk["posts_detail"],
                                             c=25, fda=fda_end)),
              (t["m2"][0], t["m2"][1].format(dropped=dropped_txt)), t["m3"], t["m4"], t["m5"],
              (t["m6"][0], t["m6"][1].format(built=built.strftime("%d.%m.%Y")))]
    topic = name(m)
    return {"title": t["title"].format(topic=topic), "topic": topic, "date": built.strftime("%d.%m.%Y"),
            "cover_sources": t["cover_sources"].format(end=meta.get("data_end") or "–", posts=tk["posts_relevant"], comments=tk["comments_used"]),
            "summary": {"headline": s["headline"], "bullets": s["bullets"][:5]},
            "summary_source": t["src_llm"] if result["summary"].get("source") == "llm" else t["src_numbers"],
            "kpis": kpis, "chart_style": CHART_STYLE, "show_conf": SHOW_CONFIDENCE, "conf": {"level": conf["level"], "text": t["conf"][conf["level"]], "why": why},
            "chart": chart(result, lang),
            "trend_text": t["trend_text"].format(y1=pct(m.get("y1_pct")), lo=pct(m.get("y1_low_pct")), hi=pct(m.get("y1_high_pct")),
                                                 y3=pct(m.get("y3_pct")), y5=pct(m.get("y5_pct"))),
            "season": season, "market_lines": market_lines,
            "market_more": t["m_more"] if (result.get("products") or {}).get("n") else "",
            "rows": [row(m, True)] + [row(r) for r in result["subtopics"][:12]],
            "post_groups": post_groups, "post_rows": max(1, (len(post_groups) + 2) // 3), "hashtags": [h for h in tk["hashtags"] if h[0] not in GENERIC_TAGS][:18],
            "comment_groups": cg, "comment_pages": comment_pages, "comment_missing": comment_missing,
            "brands": [{"name": g["label_en"], "n": g["n"], "w": round(g["n"] / top_b * 100, 1)} for g in brands],
            "prod": products_view(result, lang, img_dir),
            "method": method}


def build(run_dir: Path, langs=("en", "th"), pptx=True, keep_html=False) -> list:
    from trendlab.reports.trend import build_pdf_report as trend_report
    from trendlab.reports.shared.render import export_pptx, html_to_pdf, make_env
    result = json.loads((run_dir / artifacts.FOCUS_RESULT).read_text(encoding="utf-8"))
    brand = trend_report.load_branding()
    saved = []
    for lang in langs:
        v = view(result, lang, run_dir / "_img")
        html = make_env(lang).get_template("focus_report.html.j2").render(v=v, T=T[lang], brand=brand, lang=lang, year=datetime.now().year)
        pdf = run_dir / PDF_FILES[lang]
        if keep_html:
            pdf.with_suffix(".html").write_text(html, encoding="utf-8")
        try:
            overflow = html_to_pdf(html, pdf)
        except PermissionError:
            print(f"  ❌ เขียน {pdf.name} ไม่ได้ - ไฟล์เปิดค้างอยู่ ปิดแล้วรันใหม่")
            continue
        for item in overflow:
            print(f"  ⚠️ [{lang}] ข้อความล้นกล่อง (ย่อฟอนต์ถึงขั้นต่ำแล้ว): {item}")
        saved.append(pdf)
        print(f"  ✅ {pdf.name}")
        if pptx:
            p = export_pptx(html, pdf, lang)
            if p:
                saved.append(p)
    return saved


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="㉔ รายงานเจาะเรื่อง PDF + PPTX")
    ap.add_argument("--run", required=True, help=f"โฟลเดอร์รอบใน output/ ที่มี {artifacts.FOCUS_RESULT}")
    ap.add_argument("--lang", default="en,th")
    ap.add_argument("--no-pptx", action="store_true")
    ap.add_argument("--keep-html", action="store_true")
    a = ap.parse_args(argv)
    run_dir = RUNS_DIR / a.run
    saved = build(run_dir, tuple(x.strip() for x in a.lang.split(",") if x.strip()), not a.no_pptx, a.keep_html)
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
