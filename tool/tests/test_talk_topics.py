# -*- coding: utf-8 -*-
"""
🆕 (2026-11-03) หน้า "ผู้คนกำลังพูดถึงอะไรบ้าง" (phase6_pdf_report/talk_topics.py + search_talk.theme_pool) - LLM จัดกลุ่ม/ตั้งชื่อ โค้ดนับและตรวจ
ไม่เรียก API: LLM ปลอมตอบคำตอบที่กำหนด ตรวจว่า (1) คำตอบที่ไม่ผ่านการตรวจถูกตัด (2) ตัวเลข/ตัวอย่างนับด้วยโค้ด (3) cache ใช้ซ้ำและหมดอายุเมื่อกลุ่มเปลี่ยน

รัน: pytest main/tool/tests/test_talk_topics.py -v
"""
import json
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOL_DIR = TESTS_DIR.parent
for _p in (TOOL_DIR, TOOL_DIR / "phase6_pdf_report"):
    sys.path.insert(0, str(_p))

import pytest  # noqa: E402

import search_talk as st  # noqa: E402
import talk_topics as tt  # noqa: E402


def _q(text, geos, value=100):
    return {"query_norm": text.lower(), "query": text, "geos": geos, "max_value": value, "value": f"+{value}%"}


def _write(work, name, themes, queries):
    (work / "themes" / f"{name}.json").write_text(json.dumps({"themes": themes, "queries": queries}), encoding="utf-8")


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setattr(tt, "MIN_THEME_N", 2)
    work = tmp_path / "search_stream_work"
    (work / "themes").mkdir(parents=True)
    # ฟุตบอลอยู่ 2 หมวด (Sports / Travel) + กลุ่ม Other + ที่อยู่เว็บ; "world cup 2026" อยู่ทั้งสองหมวด (นับครั้งเดียว)
    sports = [_q("world cup 2026", "WW", 900), _q("argentina vs austria", "WW", 500), _q("เมสซี่ ล่าสุด", "TH", 300),
              _q("//spam.replit.app/", "TH", 5000), _q("how to cook rice", "TH", 10), _q("how to cook pasta", "WW", 12)]
    _write(work, "Sports", [{"name": "World Cup", "name_th": "ฟุตบอลโลก", "about": "Searches about the 2026 World Cup", "ids": [1, 2, 3, 4]},
                            {"name": "Other", "name_th": "อื่นๆ", "about": "", "ids": [5, 6]}], sports)
    travel = [_q("world cup 2026", "WW", 900), _q("brazil vs japan", "TH,WW", 400), _q("hotel bangkok", "TH", 50), _q("flight deals", "WW", 40)]
    _write(work, "Travel", [{"name": "International Matches", "name_th": "แมตช์ระหว่างประเทศ", "about": "National team fixtures", "ids": [1, 2]},
                            {"name": "Hotels", "name_th": "โรงแรม", "about": "Hotel searches", "ids": [3, 4]}], travel)
    (tmp_path / "phase_search.json").write_text("{}", encoding="utf-8")
    return tmp_path


def test_theme_pool_excludes_other_dedupes_searches_and_counts_the_ungrouped(run):
    pool = st.theme_pool(run)
    assert pool["n_searches"] == 9 and pool["n_other"] == 2                                   # world cup 2026 อยู่ 2 หมวดนับครั้งเดียว (6 + 4 - 1)
    ids = [t["id"] for t in pool["themes"]]
    assert ids == ["Sports::World Cup", "Travel::Hotels", "Travel::International Matches"] and pool["themes"][0]["n"] == 4   # ใหญ่ -> เล็ก ไม่มี Other
    assert st.theme_pool(run / "nowhere") is None
    assert st.is_junk_query("//spam.replit.app/") and st.is_junk_query("shop.example.com/x") and not st.is_junk_query("world cup 2026")


def _llm(answer):
    calls = []

    def call(system, user, max_tokens=0):
        calls.append(user)
        return json.dumps(answer)
    call.calls = calls
    return call


GOOD = {"topics": [{"topic_en": "Football matches", "topic_th": "การแข่งขันฟุตบอล", "groups": [1, 3]}]}   # 1 = World Cup, 2 = Hotels, 3 = International Matches


def test_validate_drops_answers_that_break_the_rules(run):
    rows = tt.build_topic_input(st.theme_pool(run))
    assert [r["i"] for r in rows] == [1, 2, 3] and [r["name"] for r in rows] == ["World Cup", "Hotels", "International Matches"]
    ok = tt.validate_topics(GOOD, rows)
    assert ok == [{"topic": "Football matches", "topic_th": "การแข่งขันฟุตบอล", "ids": ["Sports::World Cup", "Travel::International Matches"]}]
    bad_lang = {"topics": [{"topic_en": "ฟุตบอล", "topic_th": "ฟุตบอล", "groups": [1]}, {"topic_en": "Football", "topic_th": "Football", "groups": [1]}]}
    assert tt.validate_topics(bad_lang, rows) == []                                           # EN มีอักษรไทย / TH ไม่มีอักษรไทย
    invented = {"topics": [{"topic_en": "The 48 team tournament", "topic_th": "ฟุตบอล 48 ทีม", "groups": [1]}]}
    assert tt.validate_topics(invented, rows) == []                                           # ตัวเลข 48 ไม่อยู่ในชื่อ/คำอธิบายของกลุ่ม
    dup = {"topics": [{"topic_en": "Football", "topic_th": "ฟุตบอล", "groups": [1, 99, 1, "x", True]}, {"topic_en": "Travel", "topic_th": "ท่องเที่ยว", "groups": [1, 3]}]}
    out = tt.validate_topics(dup, rows)
    assert [o["ids"] for o in out] == [["Sports::World Cup"], ["Travel::International Matches"]]   # เลขที่ไม่มีจริง/ซ้ำ/ไม่ใช่ตัวเลขถูกตัด; ใช้ซ้ำข้ามหัวข้อไม่ได้
    assert tt.validate_topics({"topics": "x"}, rows) == [] and tt.validate_topics(None, rows) == [] and tt.validate_topics(GOOD, []) == []


def test_numbers_places_and_examples_are_counted_by_code(run):
    pool = st.theme_pool(run)
    topics, meta = tt.compute_topics(pool, tt.validate_topics(GOOD, tt.build_topic_input(pool)))
    t = topics[0]
    assert (t["rank"], t["n"], t["th"], t["ww"], t["both"]) == (1, 5, 2, 2, 1)                # WW: world cup + argentina / TH: เมสซี่ + ที่อยู่เว็บ / TH,WW: brazil
    assert t["n_groups"] == 2 and t["n_categories"] == 2
    assert all("//" not in e for e in t["examples"]) and len(t["examples"]) == len(set(t["examples"])) <= 3   # ไม่เอาที่อยู่เว็บ ไม่ซ้ำ
    assert meta == {"n_in_topics": 5, "pct_in_topics": round(5 / 9 * 100, 1), "n_other": 2, "pct_other": round(2 / 9 * 100, 1)}


def test_examples_do_not_repeat_across_topics_and_topics_are_ranked_by_size(run):
    pool = st.theme_pool(run)
    both = {"topics": [{"topic_en": "Hotels", "topic_th": "โรงแรม", "groups": [2]}, {"topic_en": "Football", "topic_th": "ฟุตบอล", "groups": [1, 3]}]}
    topics, _ = tt.compute_topics(pool, tt.validate_topics(both, tt.build_topic_input(pool)), limit=2)
    assert [t["topic"] for t in topics] == ["Football", "Hotels"] and [t["rank"] for t in topics] == [1, 2]
    shown = [e for t in topics for e in t["examples"]]
    assert len(shown) == len(set(shown))
    assert len(tt.compute_topics(pool, tt.validate_topics(both, tt.build_topic_input(pool)), limit=1)[0]) == 1      # limit ตัดหัวข้อที่เล็กกว่า


def test_describe_asks_the_llm_once_then_uses_the_cache_and_expires_it_when_groups_change(run, monkeypatch):
    llm, cache, talk = _llm(GOOD), {}, {"x": 1}
    counts = tt.describe_topics(talk, run, cache, llm_call=llm, parse=json.loads, log=lambda *_: None)
    assert counts == {"llm": 1} and len(llm.calls) == 1 and talk["topics"][0]["topic"] == "Football matches" and talk["topics_meta"]["n_in_topics"] == 5
    assert "TOPIC GROUPS" in llm.calls[0] and "world cup 2026" not in llm.calls[0]            # LLM เห็นแค่รายการกลุ่ม ไม่เห็นคำค้น
    again = {"x": 1}
    assert tt.describe_topics(again, run, cache, llm_call=None, log=lambda *_: None) == {"llm (cached)": 1} and again["topics"] == talk["topics"]
    monkeypatch.setattr(tt, "MIN_THEME_N", 3)                                                 # รายการกลุ่มที่ส่ง LLM เปลี่ยน = cache หมดอายุ
    stale = {"x": 1}
    assert tt.describe_topics(stale, run, cache, llm_call=None, log=lambda *_: None) == {} and "topics" not in stale


def test_no_llm_or_bad_answer_means_no_topics_so_the_old_page_is_used(run):
    talk = {"x": 1}
    assert tt.describe_topics(talk, run, {}, llm_call=None, log=lambda *_: None) == {} and "topics" not in talk
    bad = _llm({"topics": [{"topic_en": "ฟุตบอล", "topic_th": "x", "groups": [1]}]})
    logs = []
    assert tt.describe_topics(talk, run, {}, llm_call=bad, parse=json.loads, log=logs.append) == {} and len(bad.calls) == 2 and "topics" not in talk   # ถามซ้ำ 1 ครั้ง
    assert any("ใช้หน้าเดิม" in x for x in logs)
    assert tt.describe_topics({}, run, {}, llm_call=_llm(GOOD), log=lambda *_: None) == {}                           # ไม่ใช่รอบสาย Search (ไม่มี talk)
