# -*- coding: utf-8 -*-
"""Trend Pipeline v2 - ตัวเรียก (โค้ดจริงอยู่ที่ src/trendlab/cli.py ตั้งแต่ restructure Phase 7, 2026-11-30)

    python main.py                 # เมนูเลือกโหมด 1-4 (เหมือนเดิม)
    python main.py thai --top-n 10 # คำสั่งย่อยใช้ได้เหมือนคำสั่ง `trend` ทุกตัว - ดู `python main.py --help`

ติดตั้งแพ็กเกจแล้ว (`pip install -e . --no-deps`) ใช้คำสั่ง `trend ...` แทนได้จากทุกโฟลเดอร์
"""
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:          # รันได้แม้ยังไม่ได้ติดตั้งแพ็กเกจ
    sys.path.insert(0, str(_SRC))

from trendlab.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
