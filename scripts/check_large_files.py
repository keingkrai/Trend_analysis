"""pre-commit: กันไฟล์ใหญ่เกิน 5MB เข้า git (ข้อมูลอยู่ที่ data/ ผลรันอยู่ที่ output/ - ทั้งคู่ไม่อยู่ใน git)

    python scripts/check_large_files.py <ไฟล์...>     # pre-commit ส่งรายชื่อไฟล์ที่จะ commit มาให้
"""
import os
import sys

LIMIT = 5_000_000


def main(paths):
    big = [p for p in paths if os.path.isfile(p) and os.path.getsize(p) > LIMIT]
    for p in big:
        print(f"ไฟล์ใหญ่เกิน {LIMIT // 1_000_000}MB: {p} ({os.path.getsize(p) / 1e6:.1f}MB) - ข้อมูลวางที่ data/ ผลรันอยู่ใน output/ (ไม่อยู่ใน git)")
    return 1 if big else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
