"""بررسی خودکار پیش‌نویس‌های ترجمه با قالب ootfa-translation-segments-v1.

این ابزار فایل‌های ورودی را هرگز تغییر نمی‌دهد. حالت --fix خروجی اصلاح‌شده را
فقط در یک پوشهٔ جدید می‌نویسد.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

ZWNJ = "\u200c"
ARABIC_TO_PERSIAN = {"ي": "ی", "ى": "ی", "ك": "ک"}
ARABIC_DIGITS = {chr(0x0660 + i): chr(0x06F0 + i) for i in range(10)}
LATIN_DIGITS = {str(i): chr(0x06F0 + i) for i in range(10)}
HEX_LABEL = re.compile(r"^\s*[0-9a-fA-F]{2,4}\s*$")
LAUGH = re.compile(r"^[\sواهیهو.!؟،]*$")  # «وا ها ها!» و مانند آن
PERSIAN_WORD = re.compile(r"[\u0600-\u06FF\u200c]+")
DEFAULT_COLLOQUIAL = ["باشه", "عمرا", "میشه", "نمیشه", "اینو", "اونجا", "چیه", "کجاس"]


@dataclass
class Issue:
    level: str  # error | warning | info
    rule: str
    file: str
    id: str
    segment: int | None
    text: str
    message: str
    suggestion: str | None = None


def load_entries(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "ootfa-translation-segments-v1":
        raise ValueError(f"{path.name}: قالب پشتیبانی‌نشده {data.get('format')!r}")
    return data


def safe_fix(text: str) -> str:
    """اصلاح‌های بی‌خطر که معنی یا ساختار را تغییر نمی‌دهند."""
    for a, b in {**ARABIC_TO_PERSIAN, **ARABIC_DIGITS}.items():
        text = text.replace(a, b)
    text = re.sub(ZWNJ + r"+(?=\s|$)", "", text)
    text = re.sub(r"(?:(?<=\s)|^)" + ZWNJ + "+", "", text)
    text = re.sub(ZWNJ + "{2,}", ZWNJ, text)
    text = re.sub(r"(^|\s)(ن?می) (?=[\u0600-\u06FF])", lambda m: m.group(1) + m.group(2) + ZWNJ, text)
    return text


class Linter:
    def __init__(self, glossary: dict | None = None, extra_terms: dict | None = None,
                 max_segment_chars: int = 30, colloquial: list[str] | None = None,
                 spacing_allow: list[str] | None = None):
        self.glossary = glossary or {"terms": []}
        self.extra_terms = extra_terms or {"terms": []}
        self.max_segment_chars = max_segment_chars
        self.colloquial = colloquial if colloquial is not None else DEFAULT_COLLOQUIAL
        self.spacing_allow = set(spacing_allow or [])
        self.issues: list[Issue] = []
        self.segments: list[tuple[str, str, int, str]] = []
        self.n_entries = 0

    # ---------- per-segment rules ----------
    def _add(self, *a, **k):
        self.issues.append(Issue(*a, **k))

    def check_segment(self, fname, mid, idx, t):
        if HEX_LABEL.match(t):
            return  # برچسب داخلی آزمایشی؛ عمداً ترجمه نمی‌شود
        add = lambda lvl, rule, msg, sug=None: self._add(lvl, rule, fname, mid, idx, t, msg, sug)
        if re.search("[يكى]", t):
            add("error", "arabic-letter", "حرف عربی ي/ك/ى به‌جای ی/ک فارسی", safe_fix(t))
        if re.search("[٠-٩]", t):
            add("error", "arabic-digit", "رقم عربی به‌جای رقم فارسی", safe_fix(t))
        if re.search(ZWNJ + r"(?=\s|$)|(?:(?<=\s)|^)" + ZWNJ, t) or ZWNJ * 2 in t:
            add("error", "zwnj-edge", "نیم‌فاصلهٔ اضافه کنار فاصله یا ابتدا/انتهای متن", safe_fix(t))
        if re.search(r"(^|\s)ن?می (?=[\u0600-\u06FF])", t):
            add("warning", "mi-space", "«می/نمی» باید با نیم‌فاصله به فعل بچسبد", safe_fix(t))
        if not LAUGH.match(t) and re.search(r"[\u0600-\u06FF] ها(ی)?(?=$|[\s،.!؟])", t):
            add("warning", "ha-space", "پسوند جمع «ها/های» احتمالاً باید با نیم‌فاصله بچسبد")
        if "  " in t.strip():
            add("warning", "double-space", "دو فاصلهٔ پشت سر هم داخل متن (اگر برای چیدمان عمدی است نادیده بگیرید)")
        if re.search(r"\s[،.!؟:]", t.rstrip()) and not re.search(r"\.\.\.", t):
            add("warning", "space-before-punct", "فاصلهٔ اضافه پیش از علامت نگارشی")
        if re.search(r"[,?;]", t):
            add("warning", "latin-punct", "علامت لاتین؛ معادل فارسی «،» «؟» «؛» را به‌کار ببرید",
                t.replace(",", "،").replace("?", "؟").replace(";", "؛"))
        if re.search(r"[0-9]", t):
            add("warning", "latin-digit", "رقم لاتین در متن فارسی", "".join(LATIN_DIGITS.get(c, c) for c in t))
        latin = re.findall(r"[A-Za-z]{2,}", t)
        if latin:
            add("warning", "latin-word", f"واژهٔ لاتین ترجمه‌نشده: {', '.join(latin)}")
        elif re.search(r"[A-Za-z]", t):
            add("info", "latin-letter", "حرف لاتین تکی (مثلاً نام دکمه)؛ مطمئن شوید عمدی است")
        if len(t.strip()) > self.max_segment_chars:
            add("info", "long-segment",
                f"قطعهٔ {len(t.strip())} نویسه‌ای (> {self.max_segment_chars})؛ برآورد تقریبی است، معیار اصلی گزارش corpus-fit است")
        for w in self.colloquial:
            if re.search(rf"(^|[^\u0600-\u06FF]){w}($|[^\u0600-\u06FF\u200c])", t):
                add("info", "colloquial", f"واژهٔ محاوره‌ای «{w}»؛ با لحن کلی بازی هماهنگ باشد")

    # ---------- corpus-wide rules ----------
    def check_corpus(self):
        texts = [s[3] for s in self.segments]
        corpus = "\n".join(texts)
        tokens = collections.Counter(PERSIAN_WORD.findall(corpus))
        # ۱) یک ترکیب به چند شکل: «این جا» / «اینجا» / «این‌جا»
        bigrams = collections.Counter()
        for t in texts:
            words = PERSIAN_WORD.findall(t)
            for a, b in zip(words, words[1:]):
                if f"{a} {b}" in t:
                    bigrams[(a, b)] += 1
        for (a, b), n_space in bigrams.items():
            if len(a) < 2 or len(b) < 2:
                continue
            forms = {f"{a} {b}": n_space}
            for joined in (a + b, a + ZWNJ + b):
                if tokens.get(joined):
                    forms[joined] = tokens[joined]
            if len(forms) > 1 and not (set(forms) & self.spacing_allow):
                best = max(forms, key=forms.get)
                desc = "، ".join(f"«{f}»×{c}" for f, c in sorted(forms.items(), key=lambda x: -x[1]))
                self._add("warning", "spacing-variant", "*", "*", None, desc,
                          "یک ترکیب به چند شکل نوشته شده؛ یکی را انتخاب کنید", f"پرکاربردترین: «{best}»")
        # ۲) نام‌ها و اصطلاح‌های واژه‌نامه که بدون نیم‌فاصله/با فاصله آمده‌اند
        terms = list(self.glossary.get("terms", [])) + list(self.extra_terms.get("terms", []))
        for term in terms:
            target = term["target"]
            variants = set(term.get("variants", []))
            if ZWNJ in target:
                variants |= {target.replace(ZWNJ, " "), target.replace(ZWNJ, "")}
            for v in variants:
                if v == target:
                    continue
                n = len(re.findall(rf"(?<![\u0600-\u06FF\u200c]){re.escape(v)}(?![\u0600-\u06FF\u200c])", corpus))
                if n:
                    where = [f"{f}:{m}" for f, m, _, t in self.segments if v in t][:8]
                    self._add("warning", "term-variant", "*", "*", None, v,
                              f"شکل ناهماهنگ «{v}» ×{n} برای «{term.get('source', '?')}» ({'، '.join(where)})",
                              f"«{target}»")

    def run(self, files: list[Path]):
        for p in files:
            data = load_entries(p)
            seen = set()
            for e in data["entries"]:
                self.n_entries += 1
                if e["id"] in seen:
                    self._add("error", "duplicate-id", p.name, e["id"], None, "", "شناسهٔ تکراری در یک فایل")
                seen.add(e["id"])
                if not e.get("texts"):
                    self._add("info", "empty-entry", p.name, e["id"], None, "", "پیام بدون قطعهٔ متنی (احتمالاً عمدی)")
                for i, t in enumerate(e["texts"]):
                    self.segments.append((p.name, e["id"], i, t))
                    self.check_segment(p.name, e["id"], i, t)
        self.check_corpus()
        return self.issues


LEVEL_FA = {"error": "خطا", "warning": "هشدار", "info": "اطلاع"}


def render_markdown(issues: list[Issue], n_entries: int, n_segments: int, source_note: str = "") -> str:
    by = collections.Counter((i.level, i.rule) for i in issues)
    out = ["# گزارش کنترل کیفیت ترجمه", ""]
    if source_note:
        out += [source_note, ""]
    out += [f"- پیام‌ها: {n_entries}، قطعه‌ها: {n_segments}",
            f"- خطا: {sum(1 for i in issues if i.level == 'error')}، هشدار: {sum(1 for i in issues if i.level == 'warning')}، اطلاع: {sum(1 for i in issues if i.level == 'info')}",
            "", "| سطح | قاعده | تعداد |", "|---|---|---|"]
    for (lvl, rule), n in sorted(by.items(), key=lambda x: (["error", "warning", "info"].index(x[0][0]), -x[1])):
        out.append(f"| {LEVEL_FA[lvl]} | `{rule}` | {n} |")
    for lvl in ("error", "warning", "info"):
        group = [i for i in issues if i.level == lvl]
        if not group:
            continue
        out += ["", f"## {LEVEL_FA[lvl]}", ""]
        for rule in sorted({i.rule for i in group}):
            items = [i for i in group if i.rule == rule]
            out += [f"### `{rule}` ({len(items)})", ""]
            limit = 60 if lvl != "info" else 25
            for i in items[:limit]:
                loc = "سراسری" if i.id == "*" else f"`{i.file}` `{i.id}`#{i.segment}"
                line = f"- {loc}: {i.message} — «{i.text.strip()}»" if i.id != "*" else f"- {i.message}: {i.text}"
                if i.suggestion:
                    line += f" ← پیشنهاد: {i.suggestion}"
                out.append(line)
            if len(items) > limit:
                out.append(f"- … و {len(items) - limit} مورد دیگر (کامل در JSON)")
            out.append("")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="کنترل کیفیت ترجمه‌های ootfa (فقط خواندنی)")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--glossary", type=Path)
    ap.add_argument("--extra-terms", type=Path, default=Path(__file__).resolve().parent.parent / "config" / "extra-terms.json")
    ap.add_argument("--spacing-allow", type=Path, default=Path(__file__).resolve().parent.parent / "config" / "spacing-allow.json")
    ap.add_argument("--max-segment-chars", type=int, default=30)
    ap.add_argument("--json", type=Path, help="خروجی کامل JSON")
    ap.add_argument("--markdown", type=Path, help="گزارش Markdown")
    ap.add_argument("--source-note", default="")
    ap.add_argument("--fix-dir", type=Path, help="نسخهٔ اصلاح‌شدهٔ بی‌خطر را در این پوشهٔ جدید بنویس")
    ap.add_argument("--strict", action="store_true", help="با وجود هشدار هم کد خروج غیرصفر بده")
    a = ap.parse_args(argv)

    files = [f for f in a.files if f.name != "glossary.json" and f.name != "ui-labels.json"]
    glossary = json.loads(a.glossary.read_text(encoding="utf-8")) if a.glossary else None
    extra = json.loads(a.extra_terms.read_text(encoding="utf-8")) if a.extra_terms and a.extra_terms.exists() else None
    allow = json.loads(a.spacing_allow.read_text(encoding="utf-8"))["forms"] if a.spacing_allow and a.spacing_allow.exists() else None
    lin = Linter(glossary, extra, a.max_segment_chars, spacing_allow=allow)
    issues = lin.run(files)
    n_entries = lin.n_entries
    if a.json:
        a.json.write_text(json.dumps([asdict(i) for i in issues], ensure_ascii=False, indent=1), encoding="utf-8")
    if a.markdown:
        a.markdown.write_text(render_markdown(issues, n_entries, len(lin.segments), a.source_note), encoding="utf-8")
    if a.fix_dir:
        if a.fix_dir.exists() and any(a.fix_dir.iterdir()):
            sys.exit(f"{a.fix_dir} خالی نیست؛ برای جلوگیری از بازنویسی، پوشهٔ جدید بدهید")
        a.fix_dir.mkdir(parents=True, exist_ok=True)
        for p in files:
            data = load_entries(p)
            for e in data["entries"]:
                e["texts"] = [t if HEX_LABEL.match(t) else safe_fix(t) for t in e["texts"]]
            (a.fix_dir / p.name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    c = collections.Counter(i.level for i in issues)
    print(f"پیام: {n_entries}  قطعه: {len(lin.segments)}  خطا: {c['error']}  هشدار: {c['warning']}  اطلاع: {c['info']}")
    return 1 if c["error"] or (a.strict and c["warning"]) else 0


if __name__ == "__main__":
    sys.exit(main())
