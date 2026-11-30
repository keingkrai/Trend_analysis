# -*- coding: utf-8 -*-
"""Smoke tests for main.py's menu and its 4 modes (Phase 0 of the restructure, 2026-11-30).

Locks today's behaviour so moving files and renaming modules cannot silently change:
- which mode each menu choice / CLI flag starts
- which stage scripts each mode runs, in what order, with which env and extra args
run_stage and input() are faked: no script runs, no API is called.
"""
import argparse
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1]
from trendlab import cli as pipeline  # noqa: E402  (โค้ดของ main.py อยู่ที่ src/trendlab/cli.py ตั้งแต่ restructure Phase 7)


@pytest.fixture
def calls(monkeypatch, tmp_path):
    """Every stage main.py asks to run, as (script stem, env, extra args)."""
    log = []

    def fake_run_stage(label, rel_path, required, env, base=None, extra_args=()):
        log.append((rel_path.rsplit(".", 1)[-1], dict(env), tuple(extra_args)))
        return True

    monkeypatch.setattr(pipeline, "run_stage", fake_run_stage)
    monkeypatch.setattr(pipeline, "RUNS_DIR", tmp_path)
    return log


def typed(monkeypatch, *answers):
    it = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(it))


def stems(log):
    return [name for name, _env, _extra in log]


def args(**kw):
    base = dict(top_n=None, skip_brand=False, skip_pdf=False, pptx=False, skip_plots=False,
                run_id=None, refresh=None, thai=False, focus=None)
    return argparse.Namespace(**{**base, **kw})


# --- menu routing --------------------------------------------------------------------------------
@pytest.mark.parametrize("choice,mode_fn", [
    ("1", "run_mode_thai"), ("", "run_mode_thai"), ("2", "run_mode_refresh"),
    ("3", "run_mode_brand_lookup"), ("4", "run_mode_focus"),
])
def test_menu_choice_starts_the_right_mode(monkeypatch, choice, mode_fn):
    started = []
    for name in ("run_mode_thai", "run_mode_refresh", "run_mode_brand_lookup", "run_mode_focus"):
        monkeypatch.setattr(pipeline, name, lambda *a, _n=name: started.append(_n))
    monkeypatch.setattr(sys, "argv", ["main.py"])
    typed(monkeypatch, choice)
    pipeline.main()
    assert started == [mode_fn]


@pytest.mark.parametrize("choice", ["0", "5", "x"])
def test_unknown_menu_choice_exits(monkeypatch, choice):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    typed(monkeypatch, choice)
    with pytest.raises(SystemExit) as e:
        pipeline.main()
    assert e.value.code == 1


@pytest.mark.parametrize("argv,mode_fn", [
    (["--thai"], "run_mode_thai"), (["--focus", "กันแดด"], "run_mode_focus"),
    (["--refresh", "some_run"], "run_mode_refresh"),
])
def test_cli_flag_skips_the_menu(monkeypatch, argv, mode_fn):
    started = []
    for name in ("run_mode_thai", "run_mode_refresh", "run_mode_brand_lookup", "run_mode_focus"):
        monkeypatch.setattr(pipeline, name, lambda *a, _n=name: started.append(_n))
    monkeypatch.setattr(sys, "argv", ["main.py", *argv])
    monkeypatch.setattr("builtins.input", lambda _p="": pytest.fail("menu must not be asked"))
    pipeline.main()
    assert started == [mode_fn]


@pytest.mark.parametrize("flag", [["--topic", "x"], ["--years", "3"], ["--skip-discovery"]])
def test_removed_worldwide_flags_are_rejected(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["main.py", *flag])
    with pytest.raises(SystemExit) as e:
        pipeline.main()
    assert e.value.code == 2


# --- mode 1: Thai trends -------------------------------------------------------------------------
def test_mode_1_thai_runs_the_thai_stages_then_pdf_then_brands(calls, monkeypatch):
    typed(monkeypatch, "Mizumi", "")
    pipeline.run_mode_thai(args(top_n=7, run_id="th_run"))
    assert stems(calls) == ["ingest", "th_stream", "extract_trend_highlights", "validate_at_scale_nvidia",
                            "below_line_trends", "web_evidence", "run_stepic_report", "build_pdf_report",
                            "run_brand_coverage", "build_brand_report", "export_llm_data"]
    env = calls[0][1]
    assert env["TREND_RUN_ID"] == "th_run" and env["TREND_TOP_N"] == "7"
    assert env["TREND_TOPIC"] == pipeline.THAI_TOPIC and env["TREND_SHORT_YEAR"] == "1"
    assert calls[0][2] == ("--from-scraper",) and calls[1][2] == ("--fetch",)


def test_mode_1_skip_pdf_and_skip_brand(calls, monkeypatch):
    pipeline.run_mode_thai(args(top_n=5, run_id="th_run", skip_pdf=True, skip_brand=True))
    assert stems(calls)[-1] == "run_stepic_report"


def test_mode_1_refuses_a_run_folder_that_has_files(calls, tmp_path):
    (tmp_path / "th_run").mkdir()
    (tmp_path / "th_run" / "x.json").write_text("{}")
    with pytest.raises(SystemExit):
        pipeline.run_mode_thai(args(top_n=5, run_id="th_run"))
    assert calls == []


# --- mode 4: focus -------------------------------------------------------------------------------
def test_mode_4_focus_runs_one_stage_with_topic_and_run_id(calls):
    pipeline.run_mode_focus(args(focus="กันแดด", run_id="focus_run"))
    assert calls == [("focus", calls[0][1], ("กันแดด", "--run", "focus_run"))]
    assert calls[0][1]["TREND_RUN_ID"] == "focus_run" and calls[0][1]["TREND_TOPIC"] == "กันแดด"


def test_mode_4_skip_pdf_passes_no_report(calls):
    pipeline.run_mode_focus(args(focus="PDRN", run_id="focus_run", skip_pdf=True))
    assert calls[0][2][-1] == "--no-report"


def test_mode_4_asks_for_topic_and_exits_when_blank(calls, monkeypatch):
    typed(monkeypatch, "")
    with pytest.raises(SystemExit):
        pipeline.run_mode_focus(args())
    assert calls == []


# --- 🆕 (2026-11-30 restructure Phase 7) คำสั่งย่อย `trend ...` ----------------------------------------------
@pytest.fixture
def started(monkeypatch):
    log = []
    for name in ("run_mode_thai", "run_mode_refresh", "run_mode_brand_lookup", "run_mode_focus"):
        monkeypatch.setattr(pipeline, name, lambda *a, _n=name: log.append((_n, a[0] if a else None)))
    monkeypatch.setattr("builtins.input", lambda _p="": pytest.fail("menu must not be asked"))
    return log


def test_subcommand_thai_passes_its_options(started):
    pipeline.main(["thai", "--top-n", "7", "--run-id", "th_x", "--skip-brand"])
    (name, args), = started
    assert name == "run_mode_thai" and args.top_n == 7 and args.run_id == "th_x" and args.skip_brand


@pytest.mark.parametrize("argv,mode_fn,attr,value", [
    (["refresh", "some_run"], "run_mode_refresh", "refresh", "some_run"),
    (["focus", "กันแดด", "--skip-pdf"], "run_mode_focus", "focus", "กันแดด"),
])
def test_subcommand_starts_the_mode_with_its_argument(started, argv, mode_fn, attr, value):
    pipeline.main(argv)
    (name, args), = started
    assert name == mode_fn and getattr(args, attr) == value


def test_subcommand_brand_starts_mode_3(started):
    pipeline.main(["brand"])
    assert started == [("run_mode_brand_lookup", None)]


def test_subcommand_menu_asks_the_menu(monkeypatch):
    seen = []
    monkeypatch.setattr(pipeline, "run_mode_thai", lambda a: seen.append("thai"))
    typed(monkeypatch, "")
    pipeline.main(["menu"])
    assert seen == ["thai"]


def test_report_passes_options_through_to_the_module(monkeypatch):
    seen = {}

    def fake_run(cmd, cwd=None, env=None):
        seen["cmd"] = cmd
        return argparse.Namespace(returncode=0)

    monkeypatch.setattr(pipeline.subprocess, "run", fake_run)
    with pytest.raises(SystemExit) as e:
        pipeline.main(["report", "brand", "--run", "r1", "--brand", "Mizumi", "--pptx"])
    assert e.value.code == 0
    assert seen["cmd"][1:] == ["-m", "trendlab.reports.brand.build_brand_report", "--run", "r1", "--brand", "Mizumi", "--pptx"]


def test_every_report_kind_points_at_a_real_module():
    import importlib.util
    assert all(importlib.util.find_spec(module) for _label, module in pipeline.REPORT_MODULES.values())


def test_runs_lists_run_folders_newest_first(monkeypatch, tmp_path, capsys):
    for name in ("thailand_20261101_090000", "focus_x", "beauty_and_personal_care_20261201_100000", "_hidden"):
        (tmp_path / name).mkdir()
    monkeypatch.setattr(pipeline, "RUNS_DIR", tmp_path)
    pipeline.main(["runs"])
    out = capsys.readouterr().out
    assert out.index("beauty_and_personal_care_20261201_100000") < out.index("thailand_20261101_090000")
    assert "focus_x" in out and "_hidden" not in out
