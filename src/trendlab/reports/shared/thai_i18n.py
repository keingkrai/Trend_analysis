# -*- coding: utf-8 -*-
"""ข้อความของรอบเทรนด์ไทย (🆕 2026-11-25) - ทับ i18n.STRINGS เมื่อ meta.thai_stream (render.render_html)
รอบไทย: หน่วย = concept ความงามไทยจากพจนานุกรม, ตัวเลขจาก Google Trends Thailand + โมเดลไทย, ยืนยันด้วย Konvy / อย. / TikTok + Lemon8
ตัวเลขความแม่นยำมาจาก src/trendlab/streams/thailand/th_pool/pool_manifest.json และการทดสอบ Phase 2 (output/scratch/experiments/th_forecast_20261125)"""

THAI_STRINGS = {
    "en": {
        "cover_sources": "Search data: Google Trends Thailand (Thai and English terms) | Products and sales: Konvy | Confirmation: Thai FDA notifications",
        "briefing_search_text": "The top {n} trends in {topic} are the Thai beauty topics expected to grow fastest in Thai searches in "
                                "year @S@. They were selected from {total} topics (ingredients, product formats, concerns, claims and looks) "
                                "tracked in Google Trends Thailand and checked against Thai FDA notifications{end}.",
        "method_1_thai": "Trends are Thai beauty topics from a fixed dictionary - ingredients, product formats, skin and hair concerns, "
                         "claims, looks and user groups - each with the Thai and English words people actually use. An AI model "
                         "checked samples of what each topic's words catch (right or wrong), and also named the trends and explained their search "
                         "patterns using only the numbers in this report (see Notes). Every topic is tracked in Google Trends Thailand and worldwide, Thai FDA "
                         "cosmetic notifications, TikTok and Lemon8{total}.",
        "method_2": "Each topic's Thai and English search terms are fetched together in Google Trends Thailand and added into one monthly "
                    "series. Expected growth for years 1 to 5 = average search interest expected in that year ÷ the last 12 months, from "
                    "a random-forest model trained on about 240 Thai beauty topics (inputs: last year's growth, growth against the same "
                    "months a year earlier, momentum, distance from peak, volatility). Back-tests 2016-2022 with the tested topics "
                    "left out of training: rankings agreed with actual growth at Spearman 0.51 (year 1), 0.37 (year 2) and 0.32-0.34 "
                    "(years 3-5), against 0.34, 0.30 and 0.25-0.30 for simply assuming the recent trend continues. The expected level was "
                    "off by a median 9% (year 1), 18% (year 2), 24% (year 3) and 35% (year 5); the shaded range holds about 80% of "
                    "outcomes. Years 3-5 have wide ranges and are best read as a direction.",
        "method_3_search": "Trends are ranked by the average of two ranks: expected Thai search growth in year 1 and worldwide search "
                           "growth over the last 12 months. In a 2022-2025 test this ranking predicted which topics would get more Thai "
                           "FDA cosmetic notifications in the next 12 months (Spearman 0.26, positive in all 33 monthly tests, about 8 of "
                           "the top 10 right); past FDA notifications alone did not. Detail pages cover the top {n} trends that have "
                           "matching products{np_note} Searches show what people look up, not what they buy.",
        "method_4_need": "For Thai trends the text compared with products is the topic's own search terms from the dictionary.",
        "data_src_search_text": "Google Trends Thailand, monthly - {n} beauty topics",
        "data_src_thai_sales": "Konvy sales",
        "data_src_thai_sales_text": "sold counts of the same products seen in Oct and Nov 2026 - {n} topics with products",
        "data_src_thai_fda": "Thai FDA",
        "data_src_thai_fda_text": "cosmetic notifications up to {end} - {n} topics found",
        "data_src_thai_social": "TikTok / Lemon8",
        "data_src_thai_social_text": "{t} TikTok and {l} Lemon8 collection round(s)",
        "th_sig_konvy": "Konvy speed {v} (market 100)",
        "th_sig_new": "new products {v}",
        "th_sig_fda": "FDA {v}",
        "past_note": "",
        "pattern_label": "Search pattern -",
        "mo_th_konvy": "Selling at or above market speed",
        "mo_th_konvy_sub": "trends whose products sell at least as fast as the Konvy average",
        "mo_th_fda": "Thai FDA notifications rising",
        "mo_th_fda_sub": "trends with more notifications in the last 12 months than the 12 before",
        "method_4": "Each trend's own search terms from the dictionary are turned into numbers (text embedding) and compared with {n} beauty products at Konvy. Products are compared only within the trend's main product category (Euromonitor Level 2): closeness = top 1%, 1-5%, 5-20% of the category; sales = Konvy sold counts (top 20%, middle 60%, bottom 20%).", "method_4_l2": "Each trend's own search terms from the dictionary are turned into numbers (text embedding) and compared with {n} beauty products at Konvy. Products are compared only within the trend's main product category (Euromonitor Level 2): closeness = top 1%, 1-5%, 5-20% of the category; sales = Konvy sold counts (top 20%, middle 60%, bottom 20%).", "method_4_main": "Each trend's own search terms from the dictionary are turned into numbers (text embedding) and compared with {n} beauty products at Konvy. Products are compared only within the trend's main product category (Euromonitor Level 2): closeness = top 1%, 1-5%, 5-20% of the category; sales = Konvy sold counts (top 20%, middle 60%, bottom 20%).", "method_4_tiers": "Each trend's own search terms from the dictionary are turned into numbers (text embedding) and compared with {n} beauty products at Konvy. Products are compared only within the trend's main product category (Euromonitor Level 2): closeness = top 1%, 1-5%, 5-20% of the category; sales = Konvy sold counts (top 20%, middle 60%, bottom 20%).", "method_4_cat": "Each trend's own search terms from the dictionary are turned into numbers (text embedding) and compared with {n} beauty products at Konvy. Products are compared only within the trend's main product category (Euromonitor Level 2): closeness = top 1%, 1-5%, 5-20% of the category; sales = Konvy sold counts (top 20%, middle 60%, bottom 20%).",
        "t5_flat": "stable",
        "method_2": "Each topic's Thai and English search terms are fetched together from Google Trends Thailand and added into one monthly line. A model trained on about 240 Thai beauty topics then estimates searches in years 1-5 against the last 12 months (it looks at last year's growth, growth vs the same months a year earlier, momentum, distance from the peak and how much the line jumps). Tested on 2016-2022: the year-1 ranking matched what really happened clearly better than assuming the recent trend just continues (agreement score 0.51 vs 0.34); years 2-5 were a little better. Expected figures were typically off by about 9% in year 1 and about 35% in year 5, so read years 3-5 as a direction, not an exact number.",
        "method_3_search": "Rank = the average of two ranks: expected Thai search growth in year 1 and worldwide search growth over the last 12 months. Tested on 2022-2025: topics ranked high tended to get more Thai FDA cosmetic notifications in the following year (same direction in all 33 months tested; about 8 of the top 10 right). Detail pages cover the top {n} trends that have matching products{np_note} Searches show what people look up, not what they buy.",
        "how_to_use_text": "This report supports decisions; it is not a final answer. Every number comes from real data (Google Trends, Konvy, Thai FDA, TikTok, Lemon8). AI wrote the trend names, the search-pattern explanations, the category summaries and the Thai wording, using only those numbers - names, months and figures are checked by code. Matched products show which products are close to a trend, not proof that they meet it.",
        "near_zero": "new",
        "near_zero_long": "new - searches started from near zero",
        "th_tbl_header": "All 15 Trends at a Glance",
        "th_tbl_intro": "The {n} trends in this report in one table, ranked as on the Top 5 page. Searches = Google Trends Thailand; notifications = Thai FDA.",
        "th_tbl_trend": "Trend · category",
        "th_tbl_past": "Searches, last 12 months",
        "th_tbl_y1": "Expected year 1",
        "th_tbl_y5": "Expected year 5 (a year)",
        "th_tbl_konvy": "Konvy products",
        "th_tbl_speed": "Sales speed (market 100)",
        "th_tbl_fda": "FDA notifications, 12 months",
        "th_tbl_world": "Worldwide searches, 12 months",
        "th_tbl_peak": "Peak months",
        "th_tbl_nopeak": "no clear peak",
        "th_tbl_note_nokonvy": "Searches, last 12 months = change vs the 12 months before (actual). Expected year 1 / year 5 = average growth a year vs the last 12 months (blue = forecast). FDA notifications in brackets = change vs the 12 months before. Peak months only when the same peak repeats in at least half of the years.",
        "th_tbl_note": "Searches, last 12 months = change vs the 12 months before (actual). Expected year 1 / year 5 = average growth a year vs the last 12 months (blue = forecast). Sales speed: 100 = Konvy average; bold = at or above the market. FDA notifications in brackets = change vs the 12 months before. Peak months only when the same peak repeats in at least half of the years.",
        "cal_header": "Search Calendar | When Thai People Search Each Trend",
        "cal_intro": "Each cell = how much higher (blue) or lower (orange) searches in that month are than the trend's yearly average, averaged over 5 years (Google Trends Thailand). Framed = peak months. Trends with a clear yearly peak come first, by peak month.",
        "cal_events_label": "Thai calendar",
        "cal_same": "same peak {h} of {n} years",
        "cal_events": "New Year · haze|Valentine's · haze|hot season · haze|Songkran|hot season · school|6.6 · school|7.7|Mother's Day|graduation|Halloween|11.11 · Loy Krathong|12.12 · New Year",
        "cal_weak_sep": "No clear yearly peak (the highest month changes from year to year) - shown in grey",
        "cal_note": "A peak counts as clear when the highest month of each year falls within one month of the same peak in at least half of the years and the highest and lowest months differ by at least 20%. The Thai calendar row lists common events only - it does not show why a trend peaks.",
        "legend_actual": "Actual",
        "th_months": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",
        "ss_title": "Thai searches by month",
        "ss_sub_clear": "% vs the yearly average, 5-year average · same peak in {h} of {n} years",
        "ss_sub_weak": "% vs the yearly average, 5-year average · no clear yearly peak",
        "mb_konvy": "On Konvy now",
        "mb_konvy_val": "{p} products · {b} brands",
        "mb_konvy_top": "Top brand {b} {p}%",
        "mb_konvy_new": "new {p}%",
        "mb_konvy_none": "Not enough products on Konvy yet",
        "mb_none": "No data",
        "mb_speed": "Konvy sales speed",
        "mb_speed_unit": "(market = 100)",
        "mb_speed_sub": "{n} units sold in the last 30 days",
        "mb_speed_none": "Too few products to compare",
        "mb_fda": "Thai FDA notifications, last 12 months",
        "mb_fda_unit": "notifications",
        "mb_fda_sub": "12 months before: {prev} ({p})",
        "mb_world": "Worldwide searches, last 12 months",
        "mb_world_sub": "vs the 12 months before · world often leads Thailand",
        "th_talk_header": "What Thai People Are Talking About",
        "th_talk_intro": "Beauty topics in Thailand by product category, counted from our own data: Google Trends Thailand for {n} "
                         "beauty topics, {posts} Lemon8 posts and TikTok hashtags and videos (latest collection round).",
        "th_talk_meta": "{k} topics · Lemon8 {l} · TikTok {t}",
        "th_talk_rising": "Fastest-rising searches:",
        "th_talk_talked": "Most posted:",
        "th_talk_eg": "Post:",
        "th_talk_caveat": "Lemon8 and TikTok counts come from the latest collection round, so they show what is posted now, not change "
                          "over time. Search growth = last 12 months vs the 12 months before. Categories with the most posts come first.",
    },
    "th": {
        "cover_sources": "ข้อมูลการค้นหา: Google Trends ประเทศไทย (คำไทยและอังกฤษ) | สินค้าและยอดขาย: Konvy | ยืนยันด้วย: การจดแจ้ง อย.",
        "briefing_search_text": "{n} เทรนด์อันดับต้นในหมวด {topic} คือหัวข้อความงามไทยที่คาดว่าคนไทยจะค้นหามากขึ้นเร็วที่สุดในปีที่ @S@ "
                                "คัดจาก {total} หัวข้อ (ส่วนผสม รูปแบบสินค้า ปัญหาผิว/ผม ผลลัพธ์ และลุค) ที่ติดตามใน Google Trends "
                                "ประเทศไทย และตรวจกับการจดแจ้ง อย.{end}",
        "method_1_thai": "เทรนด์คือหัวข้อความงามไทยจากพจนานุกรมที่กำหนดไว้ ได้แก่ ส่วนผสม รูปแบบสินค้า ปัญหาผิวและผม ผลลัพธ์ "
                         "ลุค และกลุ่มผู้ใช้ แต่ละหัวข้อมีคำไทยและอังกฤษที่คนใช้จริง AI ตรวจตัวอย่างว่าคำของแต่ละหัวข้อ"
                         "จับถูกหรือผิด และตั้งชื่อเทรนด์กับอธิบายรูปแบบการค้นหาโดยใช้เฉพาะตัวเลขในรายงานนี้ (ดูหน้าหมายเหตุ) ทุกหัวข้อติดตามใน Google Trends ประเทศไทยและทั่วโลก "
                         "การจดแจ้งเครื่องสำอาง อย. TikTok และ Lemon8{total}",
        "method_2": "ดึงคำค้นภาษาไทยและอังกฤษของแต่ละหัวข้อจาก Google Trends ประเทศไทยในคำขอเดียว แล้วรวมเป็นเส้นรายเดือนเส้นเดียว "
                    "การเติบโตที่คาดในปีที่ 1 ถึง 5 = ค่าเฉลี่ยการค้นหาที่คาดในปีนั้น ÷ ค่าเฉลี่ย 12 เดือนล่าสุด จากโมเดล random forest "
                    "ที่ฝึกจาก หัวข้อความงามไทยราว 240 ตัว (ข้อมูลเข้า: การโตปีที่แล้ว การโตเทียบเดือนเดียวกันของปีก่อน แรงส่ง "
                    "ระยะห่างจากจุดสูงสุด ความผันผวน) ทดสอบย้อนหลังปี 2016-2022 โดยไม่ให้ หัวข้อ ที่ทดสอบอยู่ในชุดฝึก อันดับสอดคล้อง"
                    "กับการโตจริงที่ Spearman 0.51 (ปีที่ 1) 0.37 (ปีที่ 2) และ 0.32-0.34 (ปีที่ 3-5) เทียบกับ 0.34 0.30 และ 0.25-0.30 "
                    "ถ้าทายว่าแนวโน้มเดิมต่อไป ระดับที่คาดคลาดจากของจริงเป็นค่ากลาง 9% (ปีที่ 1) 18% (ปีที่ 2) 24% (ปีที่ 3) และ 35% "
                    "(ปีที่ 5) แถบในกราฟครอบคลุมผลจริงราว 80% ปีที่ 3-5 ช่วงกว้าง ควรอ่านเป็นทิศทาง",
        "method_3_search": "จัดอันดับด้วยค่าเฉลี่ยของ 2 อันดับ คือ การค้นหาไทยที่คาดว่าจะโตในปีที่ 1 และการค้นหาทั่วโลกที่โตใน 12 เดือนที่ผ่านมา "
                           "ทดสอบปี 2022-2025 อันดับนี้ทายได้ว่า หัวข้อ ไหนจะมีการจดแจ้งเครื่องสำอางกับ อย. มากขึ้นใน 12 เดือนข้างหน้า "
                           "(Spearman 0.26 เป็นบวกทั้ง 33 เดือนที่ทดสอบ 10 อันดับแรกถูกราว 8 ตัว) ส่วนการจด อย. ที่ผ่านมาอย่างเดียวทายไม่ได้ "
                           "หน้ารายละเอียดมี {n} เทรนด์อันดับต้นที่มีสินค้าใกล้เคียง{np_note} การค้นหาบอกว่าคนหาอะไร ไม่ได้บอกว่าซื้ออะไร",
        "method_4_need": "เทรนด์ไทย: ข้อความที่ใช้เทียบกับสินค้าคือคำค้นของหัวข้อจากพจนานุกรม",
        "data_src_search_text": "Google Trends ประเทศไทย รายเดือน - {n} หัวข้อความงาม",
        "data_src_thai_sales": "ยอดขาย Konvy",
        "data_src_thai_sales_text": "ตัวเลขขายแล้วของสินค้าเดียวกันที่เห็นทั้ง ต.ค. และ พ.ย. 2026 - {n} หัวข้อ ที่มีสินค้า",
        "data_src_thai_fda": "อย.",
        "data_src_thai_fda_text": "การจดแจ้งเครื่องสำอางถึง {end} - พบ {n} หัวข้อ",
        "data_src_thai_social": "TikTok / Lemon8",
        "data_src_thai_social_text": "เก็บ TikTok {t} รอบ และ Lemon8 {l} รอบ",
        "th_sig_konvy": "Konvy ขายเร็ว {v} (ตลาด 100)",
        "th_sig_new": "สินค้าใหม่ {v}",
        "th_sig_fda": "อย. {v}",
        "past_note": "",
        "pattern_label": "รูปแบบการค้นหา -",
        "mo_th_konvy": "ขายเร็วเท่าตลาดขึ้นไป",
        "mo_th_konvy_sub": "เทรนด์ที่สินค้าขายได้เร็วไม่น้อยกว่าค่าเฉลี่ยของ Konvy",
        "mo_th_fda": "การจดแจ้ง อย. เพิ่มขึ้น",
        "mo_th_fda_sub": "เทรนด์ที่จดแจ้ง 12 เดือนล่าสุดมากกว่า 12 เดือนก่อนหน้า",
        "method_4": "คำค้นของแต่ละเทรนด์จากพจนานุกรมถูกแปลงเป็นตัวเลข (text embedding) แล้วเทียบกับสินค้าความงาม {n} ชิ้นบน Konvy เทียบเฉพาะในหมวดสินค้าหลักของเทรนด์ (Euromonitor ระดับ 2): ความใกล้ = 1% แรก, 1-5%, 5-20% ของหมวด ; ยอดขาย = ตัวเลขขายแล้วบน Konvy (20% แรก, กลาง 60%, 20% ท้าย)", "method_4_l2": "คำค้นของแต่ละเทรนด์จากพจนานุกรมถูกแปลงเป็นตัวเลข (text embedding) แล้วเทียบกับสินค้าความงาม {n} ชิ้นบน Konvy เทียบเฉพาะในหมวดสินค้าหลักของเทรนด์ (Euromonitor ระดับ 2): ความใกล้ = 1% แรก, 1-5%, 5-20% ของหมวด ; ยอดขาย = ตัวเลขขายแล้วบน Konvy (20% แรก, กลาง 60%, 20% ท้าย)", "method_4_main": "คำค้นของแต่ละเทรนด์จากพจนานุกรมถูกแปลงเป็นตัวเลข (text embedding) แล้วเทียบกับสินค้าความงาม {n} ชิ้นบน Konvy เทียบเฉพาะในหมวดสินค้าหลักของเทรนด์ (Euromonitor ระดับ 2): ความใกล้ = 1% แรก, 1-5%, 5-20% ของหมวด ; ยอดขาย = ตัวเลขขายแล้วบน Konvy (20% แรก, กลาง 60%, 20% ท้าย)", "method_4_tiers": "คำค้นของแต่ละเทรนด์จากพจนานุกรมถูกแปลงเป็นตัวเลข (text embedding) แล้วเทียบกับสินค้าความงาม {n} ชิ้นบน Konvy เทียบเฉพาะในหมวดสินค้าหลักของเทรนด์ (Euromonitor ระดับ 2): ความใกล้ = 1% แรก, 1-5%, 5-20% ของหมวด ; ยอดขาย = ตัวเลขขายแล้วบน Konvy (20% แรก, กลาง 60%, 20% ท้าย)", "method_4_cat": "คำค้นของแต่ละเทรนด์จากพจนานุกรมถูกแปลงเป็นตัวเลข (text embedding) แล้วเทียบกับสินค้าความงาม {n} ชิ้นบน Konvy เทียบเฉพาะในหมวดสินค้าหลักของเทรนด์ (Euromonitor ระดับ 2): ความใกล้ = 1% แรก, 1-5%, 5-20% ของหมวด ; ยอดขาย = ตัวเลขขายแล้วบน Konvy (20% แรก, กลาง 60%, 20% ท้าย)",
        "t5_flat": "ทรงตัว",
        "method_2": "ดึงคำค้นภาษาไทยและอังกฤษของแต่ละหัวข้อจาก Google Trends ประเทศไทยพร้อมกัน แล้วรวมเป็นเส้นรายเดือนเส้นเดียว จากนั้นใช้โมเดลที่เรียนรู้จากหัวข้อความงามไทยราว 240 หัวข้อ คาดการค้นหาปีที่ 1-5 เทียบกับ 12 เดือนล่าสุด (โมเดลดูการโตปีที่แล้ว การโตเทียบเดือนเดียวกันของปีก่อน แรงส่ง ระยะห่างจากจุดสูงสุด และความขึ้นลงของเส้น) ทดสอบย้อนหลังปี 2016-2022: การจัดอันดับปีที่ 1 ตรงกับของจริงดีกว่าการทายว่าแนวโน้มเดิมจะไปต่อชัดเจน (คะแนนความสอดคล้อง 0.51 เทียบ 0.34) ปีที่ 2-5 ดีกว่าเล็กน้อย ตัวเลขที่คาดมักคลาดจากของจริงราว 9% ในปีที่ 1 และราว 35% ในปีที่ 5 จึงควรอ่านปีที่ 3-5 เป็นทิศทาง ไม่ใช่ตัวเลขแน่นอน",
        "method_3_search": "อันดับ = ค่าเฉลี่ยของ 2 อันดับ คือ การค้นหาในไทยที่คาดว่าจะโตในปีที่ 1 และการค้นหาทั่วโลกที่โตใน 12 เดือนที่ผ่านมา ทดสอบปี 2022-2025: หัวข้อที่อันดับสูงมักมีการจดแจ้งเครื่องสำอางกับ อย. เพิ่มขึ้นในปีถัดมา (ไปทางเดียวกันทั้ง 33 เดือนที่ทดสอบ 10 อันดับแรกถูกราว 8 ตัว) หน้ารายละเอียดมี {n} เทรนด์อันดับต้นที่มีสินค้าใกล้เคียง{np_note} การค้นหาบอกว่าคนหาอะไร ไม่ได้บอกว่าซื้ออะไร",
        "how_to_use_text": "รายงานนี้เป็นเครื่องมือช่วยตัดสินใจ ไม่ใช่คำตอบสุดท้าย ตัวเลขทุกตัวมาจากข้อมูลจริง (Google Trends, Konvy, อย., TikTok, Lemon8) ส่วนที่ AI เขียน ได้แก่ ชื่อเทรนด์ คำอธิบายรูปแบบการค้นหา สรุปรายหมวด และสำนวนภาษาไทย ใช้เฉพาะตัวเลขเหล่านั้น และชื่อ เดือน ตัวเลขถูกตรวจด้วยโค้ด สินค้าที่จับคู่ได้บอกว่าสินค้าใดใกล้เคียงเทรนด์ ไม่ใช่หลักฐานว่าตอบโจทย์เทรนด์จริง",
        "near_zero": "เพิ่งเริ่ม",
        "near_zero_long": "เพิ่งเริ่มมีคนค้นหา (จากเกือบศูนย์)",
        "th_tbl_header": "สรุป 15 เทรนด์ในหน้าเดียว",
        "th_tbl_intro": "เทรนด์ทั้ง {n} ตัวในรายงานนี้ในตารางเดียว เรียงอันดับเดียวกับหน้า Top 5 · การค้นหา = Google Trends ประเทศไทย ; การจดแจ้ง = อย.",
        "th_tbl_trend": "เทรนด์ · หมวด",
        "th_tbl_past": "ค้นหา 12 เดือนที่ผ่านมา",
        "th_tbl_y1": "คาดปีที่ 1",
        "th_tbl_y5": "คาดปีที่ 5 (ต่อปี)",
        "th_tbl_konvy": "สินค้าบน Konvy",
        "th_tbl_speed": "ความเร็วขาย (ตลาด 100)",
        "th_tbl_fda": "จดแจ้ง อย. 12 เดือน",
        "th_tbl_world": "ค้นหาทั่วโลก 12 เดือน",
        "th_tbl_peak": "เดือนที่ค้นหามาก",
        "th_tbl_nopeak": "ไม่มีพีกชัด",
        "th_tbl_note_nokonvy": "ค้นหา 12 เดือนที่ผ่านมา = เปลี่ยนจาก 12 เดือนก่อนหน้า (ข้อมูลจริง) · คาดปีที่ 1 / ปีที่ 5 = เติบโตเฉลี่ยต่อปีเทียบ 12 เดือนล่าสุด (สีน้ำเงิน = คาดการณ์) · ตัวเลขในวงเล็บของ อย. = เปลี่ยนจาก 12 เดือนก่อนหน้า · เดือนที่ค้นหามากแสดงเฉพาะเมื่อพีกเดิมซ้ำอย่างน้อยครึ่งหนึ่งของจำนวนปี",
        "th_tbl_note": "ค้นหา 12 เดือนที่ผ่านมา = เปลี่ยนจาก 12 เดือนก่อนหน้า (ข้อมูลจริง) · คาดปีที่ 1 / ปีที่ 5 = เติบโตเฉลี่ยต่อปีเทียบ 12 เดือนล่าสุด (สีน้ำเงิน = คาดการณ์) · ความเร็วขาย 100 = ค่าเฉลี่ยของ Konvy ตัวหนา = เท่าตลาดขึ้นไป · ตัวเลขในวงเล็บของ อย. = เปลี่ยนจาก 12 เดือนก่อนหน้า · เดือนที่ค้นหามากแสดงเฉพาะเมื่อพีกเดิมซ้ำอย่างน้อยครึ่งหนึ่งของจำนวนปี",
        "cal_header": "ปฏิทินการค้นหา | คนไทยค้นหาแต่ละเทรนด์เดือนไหน",
        "cal_intro": "แต่ละช่อง = เดือนนั้นค้นหามากกว่า (น้ำเงิน) หรือน้อยกว่า (ส้ม) ค่าเฉลี่ยทั้งปีของเทรนด์กี่ % เฉลี่ย 5 ปี (Google Trends ประเทศไทย) · ช่องมีกรอบ = เดือนที่ค้นหามาก · เทรนด์ที่มีพีกชัดเรียงก่อนตามเดือนที่พีก",
        "cal_events_label": "ปฏิทินไทย",
        "cal_same": "พีกซ้ำ {h} จาก {n} ปี",
        "cal_events": "ปีใหม่ · ฝุ่น|วาเลนไทน์ · ฝุ่น|หน้าร้อน · ฝุ่น|สงกรานต์|หน้าร้อน · เปิดเทอม|6.6 · เปิดเทอม|7.7|วันแม่|รับปริญญา|ฮาโลวีน|11.11 · ลอยกระทง|12.12 · ปีใหม่",
        "cal_weak_sep": "ไม่มีพีกประจำปีชัดเจน (เดือนที่สูงสุดเปลี่ยนไปทุกปี) - แสดงเป็นสีเทา",
        "cal_note": "นับว่ามีพีกชัดเมื่อเดือนสูงสุดของแต่ละปีอยู่ห่างจากพีกเดิมไม่เกิน 1 เดือนอย่างน้อยครึ่งหนึ่งของจำนวนปี และเดือนสูงสุดกับต่ำสุดต่างกันอย่างน้อย 20% · แถวปฏิทินไทยเป็นเหตุการณ์ทั่วไปเท่านั้น ไม่ได้บอกว่าเทรนด์พีกเพราะอะไร",
        "legend_actual": "ข้อมูลจริง (เทียบปีก่อน)",
        "th_months": "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.",
        "ss_title": "คนไทยค้นหาแต่ละเดือน",
        "ss_sub_clear": "% เทียบค่าเฉลี่ยทั้งปี เฉลี่ย 5 ปี · เดือนสูงสุดซ้ำ {h} จาก {n} ปี",
        "ss_sub_weak": "% เทียบค่าเฉลี่ยทั้งปี เฉลี่ย 5 ปี · ไม่มีช่วงพีกประจำปีชัดเจน",
        "mb_konvy": "สินค้าบน Konvy ตอนนี้",
        "mb_konvy_val": "{p} ชิ้น · {b} แบรนด์",
        "mb_konvy_top": "แบรนด์นำ {b} {p}%",
        "mb_konvy_new": "สินค้าใหม่ {p}%",
        "mb_konvy_none": "ยังมีสินค้าบน Konvy น้อยเกินไป",
        "mb_none": "ไม่มีข้อมูล",
        "mb_speed": "ความเร็วการขายบน Konvy",
        "mb_speed_unit": "(ตลาด = 100)",
        "mb_speed_sub": "ขายได้ {n} ชิ้นใน 30 วันล่าสุด",
        "mb_speed_none": "สินค้าน้อยเกินกว่าจะเทียบ",
        "mb_fda": "การจดแจ้ง อย. 12 เดือนล่าสุด",
        "mb_fda_unit": "รายการ",
        "mb_fda_sub": "12 เดือนก่อนหน้า: {prev} ({p})",
        "mb_world": "การค้นหาทั่วโลก 12 เดือนล่าสุด",
        "mb_world_sub": "เทียบ 12 เดือนก่อนหน้า · ทั่วโลกมักนำไทย",
        "th_talk_header": "คนไทยกำลังพูดถึงอะไร",
        "th_talk_intro": "เรื่องความงามในไทยแยกตามหมวดสินค้า นับจากข้อมูลของเราเอง: Google Trends ประเทศไทยของ {n} หัวข้อความงาม "
                         "โพสต์ Lemon8 {posts} โพสต์ และแฮชแท็กกับวิดีโอ TikTok (รอบเก็บล่าสุด)",
        "th_talk_meta": "{k} หัวข้อ · Lemon8 {l} · TikTok {t}",
        "th_talk_rising": "ค้นหาโตเร็วสุด:",
        "th_talk_talked": "โพสต์ถึงมากสุด:",
        "th_talk_eg": "โพสต์:",
        "th_talk_caveat": "ตัวเลข Lemon8 และ TikTok มาจากรอบเก็บล่าสุด จึงบอกว่าตอนนี้คนโพสต์เรื่องอะไร ยังไม่บอกการเปลี่ยนแปลง "
                          "การโตของการค้นหา = 12 เดือนล่าสุดเทียบ 12 เดือนก่อนหน้า หมวดที่มีโพสต์มากที่สุดอยู่ก่อน",
    },
}


def thai_source_rows(meta, lang):
    """แถวเพิ่มในกล่องแหล่งที่มาของรอบไทย"""
    s = THAI_STRINGS[lang]
    t = ((meta or {}).get("sources") or {}).get("thai") or {}
    rows = []
    if t.get("n_konvy"):
        rows.append((s["data_src_thai_sales"], s["data_src_thai_sales_text"].format(n=t["n_konvy"])))
    if t.get("n_fda"):
        rows.append((s["data_src_thai_fda"], s["data_src_thai_fda_text"].format(end=t.get("fda_end") or "", n=t["n_fda"])))
    if t.get("tiktok_rounds") or t.get("lemon8_rounds"):
        rows.append((s["data_src_thai_social"], s["data_src_thai_social_text"].format(t=t.get("tiktok_rounds") or 0, l=t.get("lemon8_rounds") or 0)))
    return rows
