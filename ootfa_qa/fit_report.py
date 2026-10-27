"""گزارش عمومی جاشدن متن (فقط شناسه و عدد) با ابزار خود مخزن ZELDA.

استفاده (روی ROM خودتان، خصوصی):
  python -m ootfa_qa.fit_report --zelda-src ZELDA/src --rom base.z64 \
      --font Vazirmatn-Regular.ttf --translations ZELDA/translations/fa \
      --work private/fit --out reports
"""
import argparse, collections, glob, json, re, sys
from pathlib import Path

RISK = {"EVENT", "TEXTID", "PERSISTENT", "FADE", "BOX_BREAK_DELAYED"}
PAGE = {"BOX_BREAK", "BOX_BREAK_DELAYED", "FADE", "FADE2"}


def load_translations(d):
    ents = []
    for f in sorted(glob.glob(str(Path(d) / "*.json"))):
        j = json.loads(Path(f).read_text(encoding="utf-8"))
        if j.get("format") == "ootfa-translation-segments-v1":
            ents += j["entries"]
    return {"format": "ootfa-translation-segments-v1", "entries": ents}


def logical_lines(merged):
    lines = []
    for e in merged["entries"]:
        cur = ""
        for t in e.get("translation_tokens") or []:
            if t["type"] == "text":
                cur += t["text"]
            elif t.get("name") in PAGE | {"NEWLINE", "END"}:
                lines += [l for l in cur.split("\n") if l]
                cur = ""
        lines += [l for l in cur.split("\n") if l]
    return lines


def source_pages(tokens):
    pages = [[]]
    for t in tokens:
        n = t.get("name") or "text"
        pages[-1].append(n)
        if n in PAGE:
            pages.append([])
    return pages


def main(argv=None):
    a = argparse.ArgumentParser()
    for k in ("zelda-src", "rom", "font", "translations", "work", "out"):
        a.add_argument("--" + k, required=True)
    o = a.parse_args(argv)
    sys.path.insert(0, o.zelda_src)
    from ootfa.messages import export_catalog
    from ootfa.rom import extract_english_messages
    from ootfa.translation import merge_translations
    from ootfa.stream import compile_font_for_stream, corpus_fit_report

    work = Path(o.work); work.mkdir(parents=True, exist_ok=True)
    catalog = export_catalog(extract_english_messages(Path(o.rom).read_bytes()))
    merged = merge_translations(catalog, load_translations(o.translations))
    font_dir = work / "font"
    meta = compile_font_for_stream(Path(o.font), font_dir, logical_lines(merged))
    w3 = corpus_fit_report(merged, meta, max_lines=3)
    w3w = corpus_fit_report(merged, meta, max_lines=3, auto_wrap=True)
    w4 = corpus_fit_report(merged, meta, max_lines=4, auto_wrap=True)
    w4i = {x["message_id"]: x for x in w4["results"]}
    src = {e["id"]: e for e in catalog["entries"]}
    rep = {"format": "ootfa-public-fit-report-v1",
           "scenarios": {"w3 (default)": w3["compiled"], "w3 + auto_wrap": w3w["compiled"],
                         "w4 + auto_wrap": w4["compiled"]},
           "compiled_ids": [], "skipped_ids": [], "source_4_line_page": [],
           "raw_over_1280": [], "line_too_wide": []}
    uns = []
    cnt = collections.Counter()
    for x in w3["results"]:
        mid, st = x["message_id"], x["status"]
        if st.startswith("compiled"):
            rep["compiled_ids"].append(mid); cnt["compiled"] += 1
        elif st == "unsupported":
            uns.append({"id": mid, "features": x["unsupported"]}); cnt["unsupported"] += 1
        elif st == "does-not-fit":
            r, nums = x["reason"], [int(n) for n in re.findall(r"\d+", x["reason"])]
            if "lines" in r:
                pages = source_pages(src[mid]["source_tokens"])
                four = [i for i, p in enumerate(pages) if p.count("NEWLINE") >= 3]
                safe = not any(RISK & set(pages[i]) for i in four)
                fits = w4i[mid]["status"].startswith("compiled")
                rep["source_4_line_page"].append([mid, [i + 1 for i in four], safe, fits])
                cnt["source-4-line-page"] += 1
            elif "raw bytes" in r:
                rep["raw_over_1280"].append([mid, nums[0]]); cnt["raw-over-1280"] += 1
            else:
                rep["line_too_wide"].append([mid, nums[0]]); cnt["line-too-wide"] += 1
        else:
            rep["skipped_ids"].append(mid); cnt["skipped"] += 1
    rep["summary"] = dict(cnt)
    out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    (out / "fit-report.json").write_text(json.dumps(rep, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (out / "fit-unsupported.json").write_text(json.dumps({"format": "ootfa-public-fit-unsupported-v1", "messages": uns}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(rep["scenarios"]), dict(cnt))


if __name__ == "__main__":
    main()
