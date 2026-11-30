# -*- coding: utf-8 -*-
"""
🆕 (2026-11-02) หลักฐานจากเว็บ/ข่าว (phase5_report/web_evidence.py) - ไม่เรียก API / ไม่ค้นจริง (search / fetch / LLM จำลอง)
ข้อสำคัญ: ขั้นนี้ต้อง "ไม่กระทบการทำนาย" - test_nothing_else_reads_the_web_evidence_file ตรวจว่าไม่มีโค้ดอื่นอ้างถึงไฟล์ผลลัพธ์

รัน: pytest main/tests/test_web_evidence.py -v
"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path
from trendlab.core.paths import PROJECT_ROOT  # noqa: E402

TESTS_DIR = Path(__file__).resolve().parent

from trendlab.insight import web_evidence as we  # noqa: E402

TODAY = date(2026, 11, 2)


# ---------------------------------------------------------------------------
# วันที่ / ช่วงค้น / คำค้น
# ---------------------------------------------------------------------------

def test_parse_date_reads_buddhist_era_thai_months_and_relative_dates():
    assert we.parse_date("Jun 17, 2026", TODAY) == ("2026-06-17", False)
    assert we.parse_date("Jun 17, 2569 BE", TODAY) == ("2026-06-17", False)         # SerpAPI ใส่ปี พ.ศ. ให้ผลค้นหาไทยบางรายการ
    assert we.parse_date("23 มี.ค. 2569", TODAY) == ("2026-03-23", False)
    assert we.parse_date("2 weeks ago", TODAY) == ("2026-10-19", True)             # สัมพัทธ์ = ประมาณ
    assert we.parse_date("1 สัปดาห์ที่ผ่านมา", TODAY) == ("2026-10-26", True)
    assert we.parse_date("3 hours ago", TODAY) == ("2026-11-02", True)
    assert we.parse_date("", TODAY) == (None, False)
    assert we.parse_date("Feb 31, 2026", TODAY) == (None, False)                   # วันที่ที่ไม่มีจริง


def test_search_window_is_tied_to_the_run_date_not_to_today():
    run = "beauty_and_personal_care_20261027_164405"
    assert we.run_date_of(run) == date(2026, 10, 27)
    assert we.search_window(we.run_date_of(run)) == ("10/27/2025", "10/27/2026")   # รันซ้ำวันอื่น = พารามิเตอร์เดิม = ใช้ cache เดิม


ROW = {"Trend Name": "Body Contouring", "Places": ["TH", "WW"],
       "Source Themes": [{"category": "Beauty & Fitness", "theme": "Weight", "evidence": ["wegovy pill", "ปากกา ลด น้ำหนัก", "best diet plan"]},
                         {"category": "Games", "theme": "Dress-up", "evidence": ["เล่น เกม แต่งหน้า"]}],
       "Members": "wegovy pill, ปากกา ลด น้ำหนัก, best diet plan, เล่น เกม แต่งหน้า, ปัก ปากกา ลด น้ำหนัก, retatrutide"}
STATS = {"wegovy pill": {"geos": {"WW"}, "breakout": False, "value": 900},
         "ปากกาลดน้ำหนัก": {"geos": {"TH"}, "breakout": False, "value": 300},
         "ปักปากกาลดน้ำหนัก": {"geos": {"TH"}, "breakout": True, "value": 5000},
         "retatrutide": {"geos": {"WW"}, "breakout": True, "value": 5000},
         "best diet plan": {"geos": {"TH", "WW"}, "breakout": True, "value": 9000}}


def test_pick_queries_ranks_specific_linked_beauty_terms_first_and_merges_nested_ones():
    names = [p["query"] for p in we.pick_queries(ROW, STATS)]
    # ไม่ใช่คำทั่วไป > ① ใช้ยืนยันว่าโยงความงาม > อยู่ในหมวด Beauty & Fitness/Health > มีไทย > Breakout > ค่าสูง
    assert names == ["ปากกา ลด น้ำหนัก", "wegovy pill", "เล่น เกม แต่งหน้า", "retatrutide", "best diet plan"]
    assert "ปัก ปากกา ลด น้ำหนัก" not in names                  # อยู่ในคำแรก (ซ้อนกัน) นับเป็นคำเดียว
    assert names.index("wegovy pill") < names.index("เล่น เกม แต่งหน้า")   # หมวด Beauty & Fitness ก่อนหมวด Games แม้เกมเป็นคำไทย
    assert names.index("retatrutide") < names.index("best diet plan")        # คำค้นทั่วไป (best ...) ไว้ท้ายสุด
    top = we.pick_queries(ROW, STATS, 2)
    assert [p["query"] for p in top] == ["ปากกา ลด น้ำหนัก", "wegovy pill"] and top[0]["geos"] == ["TH"] and top[0]["near"] and top[0]["evidence"]


def test_pick_queries_merges_near_duplicate_searches():
    row = {"Trend Name": "Winter Olympics", "Source Themes": [], "Members": "โอลิมปิก ฤดู หนาว ปี 2026, โอลิมปิก ฤดู หนาว 2026, nike vomero plus"}
    assert [p["query"] for p in we.pick_queries(row, {})] == ["โอลิมปิก ฤดู หนาว ปี 2026", "nike vomero plus"]   # คำที่ต่างกันแค่ "ปี" ไม่ค้นซ้ำ


def test_language_and_search_parameters():
    assert we.lang_of("ไข้กาฬหลังแอ่น", []) == ("th", "th")
    assert we.lang_of("atm marathon 2026", ["TH"]) == ("en", "th")
    assert we.lang_of("wegovy pill", ["WW"]) == ("en", "us")
    q = {"query": "wegovy pill", "geos": ["WW"]}
    news = we.search_params(q, "news", ("10/27/2025", "10/27/2026"))
    assert news["tbm"] == "nws" and news["tbs"] == "cdr:1,cd_min:10/27/2025,cd_max:10/27/2026" and news["google_domain"] == "google.com"
    assert "tbm" not in we.search_params(q, "web", ("10/27/2025", "10/27/2026"))


# ---------------------------------------------------------------------------
# ตรวจ quote
# ---------------------------------------------------------------------------

def result(title, snippet="", link="https://news.example/a", source="Example News", date_="Jun 17, 2026"):
    return {"title": title, "snippet": snippet, "link": link, "source": source, "date": date_}


def info_for(results, pages=None):
    return we.build_pack(results, pages or {})[1]


def test_locate_quote_accepts_exact_copies_even_when_quote_marks_change():
    info = info_for([result("PCOS Is Renamed PMOS: What You Need to Know", "Experts call it a “new name” for the condition")],
                    {"https://news.example/a": {"text": "The syndrome is now called PMOS. " * 12 + "It affects millions of women worldwide."}})
    assert we.locate_quote("PCOS Is Renamed PMOS: What You Need to Know", "r1", info) == ("r1", "PCOS Is Renamed PMOS: What You Need to Know", "title")
    assert we.locate_quote("Experts call it a \"new name\" for the condition", "r1", info)[2] == "snippet"       # " ตรงกับ “ ” ที่ fold แล้ว
    assert we.locate_quote("It affects millions of women worldwide.", "r1", info)[2] == "article"
    assert we.locate_quote("It affects billions of women worldwide.", "r1", info) is None                         # แต่งขึ้น
    assert we.locate_quote("renamed", "r1", info) is not None                                                      # คำสั้น แต่ตรงและ >= 3 ตัวอักษร
    assert we.locate_quote("no", "r1", info) is None                                                               # สั้นกว่า 3 ตัวอักษร


def test_locate_quote_rebinds_a_wrong_result_id_and_enforces_length_limits():
    info = info_for([result("First article about nothing"), result("Meningitis outbreak confirmed in Kent", link="https://b.example/b")])
    assert we.locate_quote("Meningitis outbreak confirmed in Kent", "r1", info)[0] == "r2"       # LLM อ้าง r1 แต่ข้อความอยู่ใน r2
    assert we.locate_quote("Meningitis outbreak confirmed in Kent", None, info)[0] == "r2"
    long_title = " ".join(["word"] * 16)
    assert we.locate_quote(long_title, "r1", info_for([result(long_title)])) is None            # เกิน 15 คำ
    thai = "ก" * 141
    assert we.locate_quote(thai, "r1", info_for([result(thai)])) is None                          # เกิน 140 ตัวอักษร (ไทยไม่เว้นวรรค)


def test_on_topic_needs_a_third_of_the_query_words_in_the_result():
    info = info_for([result("Wegovy pill now available at pharmacies"), result("Best summer dresses of the year")])
    assert we.on_topic("wegovy pill", info["r1"]) and not we.on_topic("wegovy pill", info["r2"])
    assert we.on_topic("ปากกา ลด น้ำหนัก", info_for([result("ปากกาลดน้ำหนักถูกกำหนดเป็นยาควบคุมพิเศษ")])["r1"])    # คำไทยเว้นวรรคต่างกันก็ตรง
    assert we.on_topic_text("ozempic weight loss coworker discussions", "Ozempic weight loss is now cheaper")     # คำค้นยาว: ข่าวไม่ต้องมีครบทุกคำ
    assert not we.on_topic_text("ozempic weight loss coworker discussions", "Summer dresses on sale")
    assert we.on_topic("ab", info["r2"])                                                                          # ไม่มีคำยาว >= 3 = ไม่ตัดสิน


def chat_returning(*quotes):
    return lambda system, user, label: {"quotes": [{"id": i, "text": t} for i, t in quotes]}


def test_select_items_keeps_only_verified_on_topic_quotes_with_real_publisher_url():
    results = [result("Wegovy pill now available at pharmacies", "The oral form of semaglutide", link="https://goto.example/1", source="NPR"),
               result("Wegovy pill launched in Germany", "", link="https://goto.example/2", source="Reuters"),
               result("Wegovy pill review", "", link="https://goto.example/3", source="Blocked News"),
               result("Summer dresses", "Light dresses for hot days", link="https://goto.example/4", source="Fashion")]
    pages = {"https://goto.example/1": {"status": "ok", "final_url": "https://www.npr.org/2026/wegovy-pill", "text": ""},
             "https://goto.example/2": {"status": "ok", "final_url": "https://www.reuters.com/x", "text": ""},
             "https://goto.example/3": {"status": "error", "final_url": "https://www.google.com/goto?url=abc", "text": ""},   # ตามลิงก์ไม่ถึงสำนักข่าว
             "https://goto.example/4": {"status": "ok", "final_url": "https://fashion.example/d", "text": ""}}
    q = {"query": "wegovy pill", "geos": ["WW"]}
    chat = chat_returning(("r1", "Wegovy pill now available at pharmacies"), ("r2", "Wegovy pill will cure obesity"),     # ข้อ 2 แต่งขึ้น
                          ("r3", "Wegovy pill review"), ("r4", "Summer dresses"))             # r3: ไม่มี URL สำนักข่าว / r4: คนละเรื่องกับคำค้น
    items, stats = we.select_items(chat, q, results, pages, TODAY)
    assert [(i["source"], i["quote"], i["url"], i["basis"]) for i in items] == \
           [("NPR", "Wegovy pill now available at pharmacies", "https://www.npr.org/2026/wegovy-pill", "title")]
    assert stats == {"given": 4, "verified": 1, "llm_failed": False, "dropped": {"not_in_results": 1, "no_publisher_url": 1, "off_topic": 1}}


def test_select_items_reports_over_long_quotes_separately_from_invented_ones():
    long_title = "Wegovy pill " + " ".join(["story"] * 15)
    results = [result(long_title, link="https://goto.example/1")]
    pages = {"https://goto.example/1": {"status": "ok", "final_url": "https://pub.example/a", "text": ""}}
    items, stats = we.select_items(chat_returning(("r1", long_title), ("r1", "Wegovy pill story that nobody wrote")),
                                   {"query": "wegovy pill", "geos": []}, results, pages, TODAY)
    assert items == [] and stats["dropped"] == {"too_long": 1, "not_in_results": 1}


def test_select_items_caps_quotes_per_query_and_flags_an_unusable_llm_answer():
    results = [result(f"Wegovy pill story {n}", link=f"https://goto.example/{n}") for n in range(1, 5)]
    pages = {r["link"]: {"status": "ok", "final_url": f"https://pub{n}.example/a", "text": ""} for n, r in enumerate(results, 1)}
    q = {"query": "wegovy pill", "geos": []}
    items, _ = we.select_items(chat_returning(*[(f"r{n}", f"Wegovy pill story {n}") for n in range(1, 5)]), q, results, pages, TODAY)
    assert len(items) == we.QUOTES_PER_QUERY
    items, stats = we.select_items(lambda s, u, l: None, q, results, pages, TODAY)
    assert items == [] and stats["llm_failed"] is True                                  # ไม่ใช่ "ไม่มีหลักฐาน" แบบเงียบๆ
    items, stats = we.select_items(lambda s, u, l: {"quotes": []}, q, results, pages, TODAY)
    assert items == [] and stats["llm_failed"] is False


def test_combine_mixes_publishers_and_limits_quotes_per_article():
    def it(query, source, url, n):
        return {"query": query, "quote": f"{source} quote {n}", "source": source, "url": url, "_rid": "r1"}
    a = [it("q1", "NPR", "https://npr/1", 1), it("q1", "NPR", "https://npr/1", 2), it("q1", "NPR", "https://npr/1", 3)]
    b = [it("q2", "BBC", "https://bbc/1", 1)]
    out = we.combine([a, b], cap=4)
    assert [o["quote"] for o in out] == ["NPR quote 1", "BBC quote 1", "NPR quote 2"]   # คละสำนักก่อน แล้วเติม; บทความเดียวกัน <= 2 quote
    assert all("_rid" not in o for o in out)


def test_combine_follows_query_order_and_drops_repeated_quotes():
    def it(query, source, url, quote):
        return {"query": query, "quote": quote, "source": source, "url": url}
    first = [it("specific", "BBC", "https://bbc/1", "Same story"), it("specific", "Thai PBS", "https://pbs/1", "Second story")]
    second = [it("other", "Reuters", "https://reuters/1", "same  STORY"), it("other", "AP", "https://ap/1", "Fourth story")]
    out = we.combine([first, second], cap=3)
    assert [o["quote"] for o in out] == ["Same story", "Second story", "Fourth story"]    # คำแรกได้ที่ก่อน / quote ซ้ำ (ต่างแค่ตัวพิมพ์/ช่องว่าง) ใช้ครั้งเดียว


# ---------------------------------------------------------------------------
# ดึงหน้า
# ---------------------------------------------------------------------------

ARTICLE = ("<html><body><article>" + "".join(f"<p>This is a long enough sentence number {i} about the outbreak and the vaccine.</p>" for i in range(12))
           + "</article></body></html>").encode("utf-8")


class Resp:
    def __init__(self, status=200, content=ARTICLE, url="https://news.example/story", ctype="text/html; charset=utf-8"):
        self.status_code, self.content, self.url, self.headers = status, content, url, {"content-type": ctype}


def test_fetch_article_records_the_publisher_url_after_the_google_redirect():
    page = we.fetch_article("https://www.google.com/goto?url=abc", get=lambda *a, **k: Resp())
    assert page["status"] == "ok" and page["final_url"] == "https://news.example/story" and "outbreak" in page["text"]
    paywall = we.fetch_article("https://www.google.com/goto?url=abc", get=lambda *a, **k: Resp(403, url="https://www.nytimes.com/a"))
    assert paywall["status"] == "error" and paywall["error"] == "HTTP 403" and paywall["final_url"] == "https://www.nytimes.com/a"   # ยังอ้างลิงก์ได้
    shop = we.fetch_article("https://www.google.com/goto?url=abc", get=lambda *a, **k: Resp(url="https://shopee.co.th/x"))
    assert shop["status"] == "skipped"                                                  # ลิงก์ Google ที่ไปจบที่เว็บขายของ/โซเชียล


def test_cached_article_does_not_cache_network_failures(tmp_path):
    calls = []

    def flaky(url):
        calls.append(url)
        return {"status": "error", "final_url": None, "text": "", "date": None, "error": "ReadTimeout", "transient": True}
    we.cached_article("https://x.example/a", tmp_path, flaky)
    we.cached_article("https://x.example/a", tmp_path, flaky)
    assert len(calls) == 2 and not list(tmp_path.glob("*.json"))
    ok = lambda url: {"status": "ok", "final_url": url, "text": "t", "date": None, "error": None}  # noqa: E731
    we.cached_article("https://x.example/b", tmp_path, ok)
    assert we.cached_article("https://x.example/b", tmp_path, lambda url: 1 / 0)["status"] == "ok"    # รอบสอง = จาก cache


# ---------------------------------------------------------------------------
# รันทั้งขั้น + ไม่กระทบการทำนาย
# ---------------------------------------------------------------------------

def make_run(tmp_path):
    run = tmp_path / "beauty_and_personal_care_20261027_164405"
    run.mkdir()
    stream = {"search_meta": {"month": "2099-01"}, "trends": [
        {"Trend Name": "Weight Pens", "Places": ["TH"], "Source Themes": [{"category": "Beauty", "theme": "w", "evidence": ["ปากกา ลด น้ำหนัก"]}],
         "Members": "ปากกา ลด น้ำหนัก"},
        {"Trend Name": "Not Selected", "Places": ["TH"], "Source Themes": [], "Members": "dog grooming tips"}]}
    (run / we.STREAM_FILES[we.SEARCH_STREAM]).write_text(json.dumps(stream, ensure_ascii=False), encoding="utf-8")
    (run / we.HIGHLIGHTS_FILE).write_text(json.dumps({"selected_trends": [{"trend": "Weight Pens"}]}), encoding="utf-8")
    return run


def test_run_searches_selected_trends_only_and_changes_no_other_file(tmp_path, monkeypatch):
    monkeypatch.setattr(we.ms, "CHECKPOINTS", tmp_path / "_checkpoints")
    run = make_run(tmp_path)
    before = {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in run.iterdir()}
    searches = []
    rows = [{"position": n, "title": f"ปากกาลดน้ำหนักข่าว {n}", "link": f"https://goto.example/{n}", "snippet": "ยากลุ่ม GLP-1",
             "date": "15 มี.ค. 2569", "source": f"Pub{n}"} for n in range(1, 5)]

    def search(params):
        searches.append(params)
        return {"organic_results": rows, "error": None}, True

    def fetch(url):
        return {"status": "ok", "final_url": url.replace("goto.example", "pub.example"), "text": "", "date": None, "error": None}

    result = we.run(run, search, fetch, chat_returning(("r1", "ปากกาลดน้ำหนักข่าว 1"), ("r2", "ปากกาลดน้ำหนักข่าว 2")), today=TODAY, log=lambda *a: None)
    assert len(searches) == 1 and searches[0]["tbm"] == "nws" and searches[0]["gl"] == "th"        # 1 คำค้น, ข่าวพอ = ไม่ค้นเว็บเพิ่ม
    assert list(result["trends"]) == ["Weight Pens"]                                               # เฉพาะเทรนด์ที่ ⑪ คัด
    items = result["trends"]["Weight Pens"]["items"]
    assert [i["quote"] for i in items] == ["ปากกาลดน้ำหนักข่าว 1", "ปากกาลดน้ำหนักข่าว 2"]
    assert items[0]["url"] == "https://pub.example/1" and items[0]["date"] == "2026-03-15" and items[0]["date_approx"] is False
    assert result["meta"]["quotes_given"] == 2 and result["meta"]["quotes_verified"] == 2 and result["meta"]["searches_paid"] == 1
    assert {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in run.iterdir()} == before      # run() ไม่แตะไฟล์ใดของรอบ


def _news_rows(titles, source="Pub"):
    return [{"position": n, "title": t, "link": f"https://goto.example/{abs(hash(t)) % 10**8}", "snippet": "", "date": None, "source": f"{source}{n}"}
            for n, t in enumerate(titles, 1)]


def test_covers_query_rejects_nonsense_truncated_and_off_topic_news():
    good = _news_rows([f"Wegovy pill news {n}" for n in range(3)])
    assert we.covers_query("wegovy pill", good)
    assert not we.covers_query("wegovy pill", good[:2])                                                           # น้อยกว่า 3 ผล ("eyebrows permanent b")
    assert not we.covers_query("how jiwqeetowliz zizhishtzhis weight", [])                                         # คำมั่ว ไม่มีผล
    assert not we.covers_query("wegovy pill", _news_rows(["Summer dresses", "Winter coats", "Spring shoes"]))      # มีผลแต่ไม่ใช่เรื่องของคำค้น


def test_a_rejected_query_is_skipped_and_the_next_candidate_is_tried(tmp_path, monkeypatch):
    monkeypatch.setattr(we.ms, "CHECKPOINTS", tmp_path / "_checkpoints")
    run = make_run(tmp_path)
    stream_file = run / we.STREAM_FILES[we.SEARCH_STREAM]
    stream = json.loads(stream_file.read_text(encoding="utf-8"))
    stream["trends"][0]["Members"] = "how jiwqeetowliz zizhishtzhis weight, eyebrows permanent b, wegovy pill, retatrutide, ozempic injection, mounjaro news"
    stream["trends"][0]["Source Themes"] = []
    stream_file.write_text(json.dumps(stream, ensure_ascii=False), encoding="utf-8")
    searched = []

    def search(params):
        searched.append(params["q"])
        if params["q"] == "how jiwqeetowliz zizhishtzhis weight":
            return {"organic_results": [], "error": "Google hasn't returned any results for this query."}, True
        if params["q"] == "eyebrows permanent b":
            return {"organic_results": _news_rows(["Permanent eyebrows news", "Permanent makeup"]), "error": None}, True
        return {"organic_results": _news_rows([f"{params['q']} story {n}" for n in range(4)]), "error": None}, True

    fetch = lambda url: {"status": "ok", "final_url": url.replace("goto.example", "pub.example"), "text": "", "date": None, "error": None}  # noqa: E731
    result = we.run(run, search, fetch, lambda s, u, l: {"quotes": []}, per_trend=2, today=TODAY, log=lambda *a: None)
    # คำที่ข่าวไม่พอ (2 คำแรก) ถูกข้าม -> ได้ 2 คำที่ผ่านตามจำนวนที่ขอ แล้วหยุด (ไม่ค้นคำที่เหลือ)
    assert len(searched) == 4 and result["meta"]["queries_rejected"] == 2
    queries = result["trends"]["Weight Pens"]["queries"]
    assert [q["query"] for q in queries if "rejected" not in q] == [q for q in searched if q not in ("how jiwqeetowliz zizhishtzhis weight", "eyebrows permanent b")]
    assert [q["query"] for q in queries if "rejected" in q] == ["how jiwqeetowliz zizhishtzhis weight", "eyebrows permanent b"]   # เก็บไว้ให้ตรวจย้อนหลัง


def test_nothing_else_reads_the_web_evidence_file():
    """ไม่กระทบการทำนาย: ไม่มีโค้ดอื่น (⑥-⑬ ฯลฯ) อ้างถึงโมดูลหรือไฟล์ผลลัพธ์ของขั้นนี้ - ผู้ใช้ผลลัพธ์ต้องเพิ่มชื่อในรายการอนุญาตตรงนี้
    พร้อมเหตุผลว่าทำไมไม่กระทบการทำนาย:
      main.py        - เรียกเป็นขั้นไม่บังคับหลัง ⑫ (ไม่ส่งอะไรเข้าขั้นอื่น)
      report_data.py - ⑯ อ่านไฟล์ไปแสดงเป็นกล่อง "ข่าวและบทความ" + หน้ารายการบทความ (ช่อง t["web"] / meta.web_docs ที่เทมเพลตแสดงเท่านั้น ไม่มีตัวเลข/อันดับ/เกรด)
      test_pdf_report.py - เทสต์ของกล่องข้างบน
      run_stepic_report.py / stepic_evidence.py - (Phase 3) ⑭-⑮ ให้ 3 มิติ STEPIC (Technology / Environment / Policy) เห็น quote ข่าวเป็นหลักฐานเพิ่ม: ผล STEPIC
        (phase4_stepic_*.json / insight_master_report.md) มีแต่รายงาน ⑯ อ่าน (⑬ แค่ต่อท้ายไฟล์ md) และบทสรุปรวม (Takeaway / Signals) ไม่เห็นข่าว (stepic_evidence.search_view)
      test_stepic_evidence.py - เทสต์ของข้างบน
      export_trend_origin.py - Excel ที่มาของเทรนด์ (2026-11-17) อ่านไฟล์ไปแสดงเป็นชีต "หลักฐานข่าว" อย่างเดียว (ไม่ส่งอะไรเข้าขั้นอื่น ไม่เขียนผลกลับ)"""
    allowed = {"src/trendlab/insight/web_evidence.py", "tests/test_web_evidence.py", "main.py", "src/trendlab/cli.py",
               "src/trendlab/reports/trend/report_data.py", "tests/test_pdf_report.py",
               "src/trendlab/insight/run_stepic_report.py", "src/trendlab/insight/stepic_evidence.py", "tests/test_stepic_evidence.py",
               "src/trendlab/streams/search/export_trend_origin.py",
               "tests/test_main_modes.py",
               "src/trendlab/core/artifacts.py",
               "scripts/migrate_runs.py"}   # migrate_runs: แค่เปลี่ยนชื่อไฟล์ของรอบเก่า ไม่ได้อ่าน   # artifacts: แค่ตั้งชื่อไฟล์ (WEB_EVIDENCE) ไม่ได้อ่าน   # test_main_modes: ลำดับขั้นของ main.py (ชื่อโมดูลอย่างเดียว ไม่อ่านไฟล์)
    offenders = []
    for path in [p for d in ("src", "tests", "scripts") for p in (PROJECT_ROOT / d).rglob("*.py")] + [PROJECT_ROOT / "main.py"]:
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        if rel in allowed or "_backups" in path.parts or "_experiments" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "web_evidence" in text or "WEB_EVIDENCE" in text:   # ชื่อไฟล์ผ่าน artifacts.WEB_EVIDENCE ตั้งแต่ restructure Phase 2
            offenders.append(rel)
    assert offenders == []
