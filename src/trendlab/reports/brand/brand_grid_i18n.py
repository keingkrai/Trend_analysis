# -*- coding: utf-8 -*-
"""
⑰ ข้อความของเกรดแบบช่อง 2x2 "ความคล้ายเทรนด์ x ยอดขาย" (🆕 2026-10-29, เจ้าของงานสั่ง) - แยกไฟล์จาก brand_i18n เพื่อไม่ให้ไฟล์เดิมยาวขึ้นอีก

เกรดสินค้า = ช่องในกราฟ 2x2 (เทียบในหมวด L2 ของเทรนด์ทั้งสองแกน) แทนเกรดตามความคล้ายล้วน -> ข้อความที่นิยามระดับ / เกรดรวม / วิธีอ่าน / ข้อจำกัด
เปลี่ยนตาม ใช้เมื่อ brand context มี rule (config fit_sales) - brand_i18n.with_l2_strings ซ้อนชุดนี้ทับ L2_STRINGS อีกชั้น
{p} / {ps} = top % ของความคล้ายที่นับว่า "ตรงเทรนด์", {s} / {ss} = top % ของยอดขายที่นับว่า "ขายดี" (config fit_sales)
"""

GRID_STRINGS = {
    "en": {
        "lvd_excellent": "close to the trend (top {p}% of the category) and sells well (top {s}%)",
        "lvd_good": "sells well (top {s}%) but is not close to the trend",
        "lvd_average": "close to the trend but does not sell as well",
        "lvd_below_average": "neither close to the trend nor a top seller, or no product in the trend's category",
        "overall_line_excellent": "{lvb} in {k} of {n} graded trends - most trends have a product that is both close to the trend and a "
                                  "top seller of its category.",
        "overall_line": "{lvb} in {k} of {n} graded trends.",
        "overall_line_below": "{lvb} in only {k} of {n} graded trends - in most trends none of the products is close to the trend or a "
                              "top seller.",
        "overall_rule": "Overall = the highest level reached by more than half of the graded trends. Level = the box where the brand's best "
                        "product falls when closeness to the trend and sales are both compared with the trend's category.",
        "no_sales_note": "Not graded (no sales data for {brand}'s products in the trend's category): {trends}.",
        "no_sales_tag": "No sales data",
        "no_sales_msg": "{brand} has products in this trend's category ({cats}) but none has sales data at Konvy, so the trend is not graded.",
        "pct_row": "Closeness to the trend",
        "pct_val": "top {p}% of the category (rank #{rank})",
        "sales_row": "Sales in category",
        "sales_hi": "top {p}% of the category",
        "sales_lo": "outside the top {s}%",
        "sales_unknown": "No sales data",
        "sold_out": "out of stock",
        "sl_sold": "{n} sold",
        "sl_zero": "no sales yet",
        "sl_reviews": "{n} reviews",
        "sales_short_hi": "Top seller (top {p}%)",
        "sales_short_lo": "Sells less",
        "cell_excellent": "Close to the trend + sells well", "cell_good": "Sells well, not close to the trend",
        "cell_average": "Close to the trend, sells less", "cell_below_average": "Not close, sells less",
        "gm_question": "Where {brand}'s products fall: closeness to the trend x sales, both within the category",
        "gm_x_lo": "Not close to the trend", "gm_x_lo_sub": "beyond the top {p}%",
        "gm_x_hi": "Close to the trend", "gm_x_hi_sub": "top {p}% of the category",
        "gm_y_hi": "Sells well", "gm_y_hi_sub": "top {s}%",
        "gm_y_lo": "Sells less", "gm_y_lo_sub": "below the top {s}%",
        "gm_axis_x": "Closeness to the trend among the category's products  →",
        "gm_axis_y": "Sales in the category|↑ higher",
        "gm_lg_you": "A {brand} product", "gm_lg_hl": "Best product of each box",
        "gm_count": "{n} products in this category · {b} from {brand}",
        "gm_cell_none": "No {brand} product in this box",
        "gm_cell_n": "{n} product(s) in this box",
        "gm_fit_top": "top {p}% closeness",
        "gm_unknown": "{n} {brand} product(s) in this category have no sales data and are not drawn.",
        # 🆕 (2026-11-03) หน้า 3 = ตาราง 4 แถวความคล้าย x 3 คอลัมน์ยอดขาย (หัวแถว/คอลัมน์ใช้ข้อความ l2_* ของรายงานเทรนด์ - แปลงเป็นช่องของแบรนด์ที่นี่)
        "bg_tag_you": "{brand}", "bg_tag_you_n": "{brand} · {n} products", "bg_tag_mkt": "Market's closest",
        "bg_lg_you": "{brand}'s closest product in the box", "bg_lg_mkt": "Market's closest product (no {brand} product in the box)",
        "bg_take": "{brand} has {k} products in {category} with sales data, in {b} of the 12 boxes - the trend's level comes from its best box: {level}.",
        "bg_take1": "{brand} has 1 product in {category} with sales data, in 1 of the 12 boxes - the trend's level comes from its best box: {level}.",
        "bg_note": "Rows: closeness to the trend (rank among the {total} products of {category}). Columns: sales in the category at Konvy (units sold to "
                   "date x current price, so older products are favoured). Each box shows the {brand} product closest to the trend when there is one, "
                   "otherwise the market's closest product in lighter colour. Colour = level: close (top {ps}%) and sells well (top {s}%) = Excellent.",
        "gm_note": "Each dot = one {brand} product with sales data. Closeness = rank among the {total} products of {category} by how well the "
                   "product description matches the trend (close = top {p}%). Sales = units sold to date x current price at Konvy, ranked within "
                   "the same category (top {s}% = sells well); products that are out of stock are ranked by reviews. Sales are cumulative, so "
                   "older products have had longer to build them. Position inside a box is approximate; only the box lines are exact.",
        "m_fit": "For each trend: (1) category - the trend's one main product category (Euromonitor Level 2) is the "
                 "category holding the most of the Konvy products closest to the trend (the closest 1% "
                 "of the {n} compared); complementary categories are not counted. (2) two measures, both compared with "
                 "all products of that category: closeness to the trend (close = top {ps}%) and sales (sells well = "
                 "top {ss}%). (3) level = the box: Excellent = close to the trend and sells well; Good = sells well "
                 "but not close to the trend; Average = close to the trend but does not sell as well; Below average = "
                 "neither (or no product in the category). The trend's level is the level of {brand}'s best product in "
                 "that category (Excellent > Good > Average > Below average). A trend where none of {brand}'s products "
                 "has sales data is not graded and is left out of the overall count. Overall fit = the highest level "
                 "reached by more than half of the graded trends (that level or better); exactly half does not count, "
                 "so 'most trends' always holds.",
        "m_matrix": "Action combines expected search growth in year @S@ from the trend report (at or above the median of the top trends = "
                    "higher growth) with the level (Excellent and Good = strong position): Defend = higher growth and a strong position; "
                    "Build = higher growth but no strong product yet; Maintain = lower growth and a strong position; Monitor = lower growth "
                    "and a weak position.",
        "m_limits": "A closeness score shows how closely product text matches the trend description - not quality or consumer preference, and "
                    "it has not yet been validated against human judgement. Sales come from the product page at Konvy: units sold to date (all "
                    "time, so older products are favoured) x the current price, an estimate and not revenue; products without a sales counter "
                    "or not sold at Konvy have no sales data and are not graded. Gift sets and bundles are included in their category. Level 2 "
                    "categories are broad (for example Skin Care mixes serums, masks and cleansers), so a product is compared with many "
                    "different product types and prices. Use the levels to prioritise discussion, not as a final verdict.",
        "trend_note": "Category = the trend's main product category: the category holding the most of the products closest "
                      "to the trend (complementary categories are not counted). Closeness and sales are each ranked against "
                      "all products of that category; the level is the box in the closeness x sales chart. Top 5 = the best "
                      "matches for the trend in the whole category, any brand. 'Match' = the product description is close "
                      "to the trend; not yet verified by people.",
    },
    "th": {
        "lvd_excellent": "ตรงเทรนด์ (อยู่ใน {p}% แรกของหมวด) และขายดี (อยู่ใน {s}% แรก)",
        "lvd_good": "ขายดี (อยู่ใน {s}% แรก) แต่ไม่ตรงเทรนด์",
        "lvd_average": "ตรงเทรนด์ แต่ยังขายไม่ดี",
        "lvd_below_average": "ไม่ตรงเทรนด์และขายไม่ดี หรือไม่มีสินค้าในหมวดของเทรนด์",
        "overall_line_excellent": "{lvb} {k} จาก {n} เทรนด์ที่ให้เกรดได้ - ส่วนใหญ่มีสินค้าที่ทั้งตรงเทรนด์และขายดีในหมวดของตัวเอง",
        "overall_line": "{lvb} {k} จาก {n} เทรนด์ที่ให้เกรดได้",
        "overall_line_below": "{lvb} แค่ {k} จาก {n} เทรนด์ที่ให้เกรดได้ - ส่วนใหญ่ยังไม่มีสินค้าที่ตรงเทรนด์หรือขายดี",
        "overall_rule": "ภาพรวม = ระดับสูงสุดที่เทรนด์ที่ให้เกรดได้เกินครึ่งทำได้ถึง · ระดับ = ช่องที่สินค้าที่ดีที่สุดของแบรนด์ตกอยู่ เมื่อเทียบ"
                        "ทั้งความตรงเทรนด์และยอดขายกับสินค้าในหมวดของเทรนด์",
        "no_sales_note": "ไม่ได้ให้เกรด (สินค้าของ {brand} ในหมวดของเทรนด์ไม่มีข้อมูลยอดขาย): {trends}",
        "no_sales_tag": "ไม่มีข้อมูลยอดขาย",
        "no_sales_msg": "{brand} มีสินค้าในหมวดของเทรนด์นี้ ({cats}) แต่ไม่มีชิ้นไหนมีข้อมูลยอดขายบน Konvy จึงไม่ให้เกรดเทรนด์นี้",
        "pct_row": "ความตรงเทรนด์",
        "pct_val": "อยู่ใน {p}% แรกของหมวด (อันดับ {rank})",
        "sales_row": "ยอดขายในหมวด",
        "sales_hi": "อยู่ใน {p}% แรกของหมวด",
        "sales_lo": "ไม่ถึง {s}% แรก",
        "sales_unknown": "ไม่มีข้อมูลยอดขาย",
        "sold_out": "ของหมด",
        "sl_sold": "ขายแล้ว {n} ชิ้น",
        "sl_zero": "ยังขายไม่ได้",
        "sl_reviews": "รีวิว {n}",
        "sales_short_hi": "ขายดี (อยู่ใน {p}% แรก)",
        "sales_short_lo": "ขายได้น้อยกว่า",
        "cell_excellent": "ตรงเทรนด์ + ขายดี", "cell_good": "ขายดี แต่ไม่ตรงเทรนด์",
        "cell_average": "ตรงเทรนด์ แต่ยังขายไม่ดี", "cell_below_average": "ไม่ตรงเทรนด์ และขายไม่ดี",
        "gm_question": "สินค้าของ {brand} ตกอยู่ช่องไหน: ความตรงเทรนด์ x ยอดขาย เทียบในหมวดเดียวกันทั้งคู่",
        "gm_x_lo": "ไม่ตรงเทรนด์", "gm_x_lo_sub": "ไม่ถึง {p}% แรก",
        "gm_x_hi": "ตรงเทรนด์", "gm_x_hi_sub": "{p}% แรกของหมวด",
        "gm_y_hi": "ขายดี", "gm_y_hi_sub": "{s}% แรก",
        "gm_y_lo": "ขายได้น้อยกว่า", "gm_y_lo_sub": "ไม่ถึง {s}% แรก",
        "gm_axis_x": "ความตรงเทรนด์เทียบสินค้าในหมวด  →",
        "gm_axis_y": "ยอดขายในหมวด|↑ สูงกว่า",
        "gm_lg_you": "สินค้าของ {brand}", "gm_lg_hl": "สินค้าที่ดีที่สุดของแต่ละช่อง",
        "gm_count": "{n} ชิ้นในหมวดนี้ · ของ {brand} {b} ชิ้น",
        "gm_cell_none": "ไม่มีสินค้า {brand} ในช่องนี้",
        "gm_cell_n": "{n} ชิ้นในช่องนี้",
        "gm_fit_top": "ตรงเทรนด์ {p}% แรก",
        "gm_unknown": "สินค้าของ {brand} ในหมวดนี้ {n} ชิ้นไม่มีข้อมูลยอดขาย จึงไม่ได้วาดในกราฟ",
        # 🆕 (2026-11-03) หน้า 3 = ตาราง 4 แถวความคล้าย x 3 คอลัมน์ยอดขาย
        "bg_tag_you": "{brand}", "bg_tag_you_n": "{brand} · {n} ชิ้น", "bg_tag_mkt": "ชิ้นที่ใกล้สุดในตลาด",
        "bg_lg_you": "สินค้าของ {brand} ที่ใกล้เทรนด์ที่สุดในช่อง", "bg_lg_mkt": "สินค้าตลาดที่ใกล้เทรนด์ที่สุด (ช่องที่ {brand} ไม่มีสินค้า)",
        "bg_take": "{brand} มีสินค้าที่มีข้อมูลยอดขายใน {category} {k} ชิ้น อยู่ใน {b} จาก 12 ช่อง - ระดับของเทรนด์มาจากช่องที่ดีที่สุด: {level}",
        "bg_take1": "{brand} มีสินค้าที่มีข้อมูลยอดขายใน {category} 1 ชิ้น อยู่ใน 1 จาก 12 ช่อง - ระดับของเทรนด์มาจากช่องที่ดีที่สุด: {level}",
        "bg_note": "แถว: ความคล้ายกับเทรนด์ (อันดับในสินค้าทั้ง {total} ชิ้นของ {category}) คอลัมน์: ยอดขายในหมวดบน Konvy (จำนวนที่ขายแล้วสะสม "
                   "x ราคาปัจจุบัน สินค้าที่วางขายมานานจึงได้เปรียบ) แต่ละช่องแสดงสินค้าของ {brand} ที่ใกล้เทรนด์ที่สุดถ้ามี ไม่มีก็แสดงสินค้าตลาดที่ใกล้เทรนด์ที่สุด "
                   "ด้วยสีจาง สีช่อง = ระดับ: คล้ายเทรนด์ ({ps}% แรก) และขายดี ({s}% แรก) = Excellent",
        "gm_note": "จุดแต่ละจุด = สินค้าของ {brand} 1 ชิ้นที่มีข้อมูลยอดขาย · ความตรงเทรนด์ = อันดับในสินค้า {total} ชิ้นของหมวด {category} ตามความใกล้"
                   "ของคำอธิบายสินค้ากับเทรนด์ (ตรง = {p}% แรก) · ยอดขาย = จำนวนที่ขายแล้วสะสมบน Konvy x ราคาปัจจุบัน จัดอันดับในหมวดเดียวกัน "
                   "(ขายดี = {s}% แรก) สินค้าที่ของหมดจัดอันดับด้วยรีวิวแทน · ยอดขายเป็นยอดสะสม สินค้าที่ขายมานานจึงได้เปรียบ · "
                   "ตำแหน่งจุดในช่องเป็นค่าประมาณ มีแค่เส้นแบ่งช่องที่เป็นเส้นตัดจริง",
        "m_fit": "ในแต่ละเทรนด์: (1) หมวด - หมวดหลักหมวดเดียว (Euromonitor Level 2) ของเทรนด์ คือหมวดที่มีสินค้า "
                 "Konvy ที่ใกล้เทรนด์ที่สุด (1% แรกจาก {n} ชิ้น) อยู่มากที่สุด ไม่นับหมวดควบคู่ (2) "
                 "วัด 2 อย่าง เทียบกับสินค้าทั้งหมวดนั้นทั้งคู่: ความตรงเทรนด์ (ตรง = {ps}% แรก) และยอดขาย (ขายดี = "
                 "{ss}% แรก) (3) ระดับ = ช่องที่สินค้าตกอยู่: Excellent = ตรงเทรนด์และขายดี, Good = "
                 "ขายดีแต่ไม่ตรงเทรนด์, Average = ตรงเทรนด์แต่ยังขายไม่ดี, Below average = ไม่ตรงและขายไม่ดี "
                 "(หรือไม่มีสินค้าในหมวด) ระดับของเทรนด์ = ระดับของสินค้าที่ดีที่สุดของ {brand} ในหมวดนั้น (Excellent "
                 "> Good > Average > Below average) เทรนด์ที่สินค้าของ {brand} "
                 "ไม่มีข้อมูลยอดขายสักชิ้นจะไม่ให้เกรดและไม่นับในภาพรวม ภาพรวมของแบรนด์ = "
                 "ระดับสูงสุดที่เทรนด์ที่ให้เกรดได้เกินครึ่งทำได้ถึง (นับระดับนั้นหรือดีกว่า) ครึ่งพอดีไม่นับ คำว่า "
                 "\"เทรนด์ส่วนใหญ่\" จึงเป็นจริงเสมอ",
        "m_matrix": "แนวทางรวมการเติบโตของการค้นหาที่คาดในปีที่ @S@ จากรายงานเทรนด์ (ตั้งแต่ค่ากลางของเทรนด์อันดับต้นขึ้นไป = คาดว่าเพิ่มมาก) "
                    "กับระดับ (Excellent และ Good = ตำแหน่งแข็ง): ปกป้อง = เพิ่มมากและตำแหน่งแข็ง, สร้างใหม่ = เพิ่มมากแต่ยังไม่มีสินค้าที่แข็ง, "
                    "รักษาไว้ = เพิ่มน้อยกว่าแต่ตำแหน่งแข็ง, เฝ้าดู = เพิ่มน้อยกว่าและตำแหน่งยังไม่แข็ง",
        "m_limits": "คะแนนความตรงเทรนด์วัดว่าข้อความของสินค้าใกล้กับคำอธิบายเทรนด์แค่ไหน ไม่ใช่คุณภาพหรือความชอบของผู้บริโภค และยังไม่เคยตรวจเทียบกับการ"
                    "ตัดสินของคน · ยอดขายมาจากหน้าสินค้าบน Konvy: จำนวนที่ขายแล้วสะสมตลอดอายุสินค้า (สินค้าที่ขายมานานจึงได้เปรียบ) x ราคาปัจจุบัน "
                    "เป็นค่าประมาณ ไม่ใช่รายได้จริง สินค้าที่ไม่มีตัวนับยอดขายหรือไม่ได้ขายบน Konvy ไม่มีข้อมูลยอดขายและไม่ให้เกรด · ชุดของขวัญ/เซ็ตรวมอยู่ในหมวด"
                    "ของตัวเอง · หมวดระดับ 2 กว้าง (เช่น Skin Care รวมเซรั่ม มาสก์ และคลีนเซอร์) สินค้าจึงถูกเทียบกับสินค้าหลายชนิดและหลายราคา · "
                    "ใช้ระดับเพื่อจัดลำดับการพูดคุย ไม่ใช่คำตัดสินสุดท้าย",
        "trend_note": "หมวด = หมวดหลักของเทรนด์ คือหมวดที่มีสินค้าใกล้เทรนด์ที่สุดอยู่มากที่สุด (ไม่นับหมวดควบคู่) · "
                      "ความตรงเทรนด์และยอดขายจัดอันดับเทียบกับสินค้าทั้งหมวดอย่างละอัน ระดับ = ช่องในกราฟความตรงเทรนด์ x "
                      "ยอดขาย · Top 5 = สินค้าที่ตรงเทรนด์ที่สุดทั้งหมวด ทุกแบรนด์ · ตรงเทรนด์ = "
                      "คำอธิบายสินค้าใกล้กับเทรนด์ ยังไม่ได้ตรวจยืนยันโดยคน",
    },
}
