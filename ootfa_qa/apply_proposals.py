"""اعمال پیشنهادهای اصلاح روی «کپی» فایل‌های ترجمه.

هر پیشنهاد فقط وقتی اعمال می‌شود که متن فعلی قطعه دقیقاً برابر «old» باشد. پس اگر
Codex یا مترجم در این فاصله آن قطعه را عوض کرده باشد، پیشنهاد رد می‌شود و گزارش می‌شود.
فایل‌های ورودی هرگز تغییر نمی‌کنند؛ خروجی در پوشهٔ جدید نوشته می‌شود.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


def apply(translations_dir: Path, proposals: list[dict], out_dir: Path, kinds: set[str] | None = None):
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit(f"{out_dir} خالی نیست؛ پوشهٔ جدید بدهید")
    out_dir.mkdir(parents=True, exist_ok=True)
    docs = {}
    for p in sorted(translations_dir.glob("*.json")):
        shutil.copyfile(p, out_dir / p.name)
        if p.name not in ("glossary.json", "ui-labels.json"):
            docs[p.name] = json.loads(p.read_text(encoding="utf-8"))
    applied, rejected, skipped = [], [], []
    for pr in proposals:
        if kinds and pr.get("kind") not in kinds:
            skipped.append(pr); continue
        doc = docs.get(pr["file"])
        entry = next((e for e in doc["entries"] if e["id"] == pr["id"]), None) if doc else None
        if entry is None or pr["segment"] >= len(entry["texts"]):
            rejected.append({**pr, "why": "پیام یا قطعه پیدا نشد"}); continue
        if entry["texts"][pr["segment"]] != pr["old"]:
            rejected.append({**pr, "why": "متن فعلی با old یکی نیست (احتمالاً قبلاً تغییر کرده)"}); continue
        entry["texts"][pr["segment"]] = pr["new"]
        applied.append(pr)
    for name, doc in docs.items():
        (out_dir / name).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return applied, rejected, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description="اعمال پیشنهادها روی کپی ترجمه‌ها")
    ap.add_argument("translations_dir", type=Path)
    ap.add_argument("proposals", type=Path, nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--kind", action="append", help="فقط این نوع‌ها (auto-safe، term، spacing، manual)")
    a = ap.parse_args(argv)
    props = []
    for f in a.proposals:
        props += json.loads(f.read_text(encoding="utf-8"))["proposals"]
    applied, rejected, skipped = apply(a.translations_dir, props, a.out, set(a.kind) if a.kind else None)
    print(f"اعمال: {len(applied)}  رد: {len(rejected)}  نادیده: {len(skipped)}  ← {a.out}")
    for r in rejected:
        print(f"  رد شد {r['file']} {r['id']}#{r['segment']}: {r['why']}")
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main())
