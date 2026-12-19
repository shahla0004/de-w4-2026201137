"""Bir dəfə işlədin:  python set_id.py <TƏLƏBƏ_ID>   (ID-ni hər yerdə əvəz edir)"""
import sys, re
from pathlib import Path
if len(sys.argv) != 2 or not sys.argv[1].isdigit():
    sys.exit("İstifadə: python set_id.py 1234")
sid = sys.argv[1]
root = Path(__file__).parent
old = next(root.glob("dags/week4_*.py"))
new = root / "dags" / f"week4_{sid}.py"
old.rename(new)
for f in [new, root/"src/config.py", *root.glob("*.md")]:
    t = f.read_text(encoding="utf-8")
    t = t.replace('STUDENT_ID = "0000"', f'STUDENT_ID = "{sid}"')
    t = t.replace('os.getenv("STUDENT_ID", "0000")', f'os.getenv("STUDENT_ID", "{sid}")')
    t = t.replace("<ID>", sid)
    f.write_text(t, encoding="utf-8")
print(f"ID={sid} təyin edildi: {new.name}")
