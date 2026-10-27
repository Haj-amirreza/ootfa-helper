# ootfa-helper

ابزارهای کمکی پروژهٔ ترجمهٔ فارسی **Ocarina of Time**. این مخزن جدا از مخزن اصلی [`Haj-amirreza/ZELDA`](https://github.com/Haj-amirreza/ZELDA) ساخته شده است.

**قانون اصلی:** این مخزن هیچ فایلی از مخزن `ZELDA` را تغییر نمی‌دهد. ابزارها فایل‌های ترجمه را **فقط می‌خوانند**. هر اصلاحی فقط در یک پوشهٔ خروجی جدید نوشته می‌شود. بعد خود کاربر یا Codex تصمیم می‌گیرد آن را به مخزن اصلی ببرد یا نه.

> هیچ ROM، دارایی استخراج‌شده یا متن اصلی بازی در این مخزن قرار نمی‌گیرد.

## محتوا

| مسیر | کاربرد |
|---|---|
| `ootfa_qa/lint.py` | کنترل کیفیت خودکار ترجمه‌ها (قالب `ootfa-translation-segments-v1`) |
| `ootfa_qa/apply_proposals.py` | اعمال پیشنهادها روی **کپی** ترجمه‌ها، با بررسی متن قبلی |
| `proposals/consistency.json` | ۱۰۲ اصلاح یکدستی نام‌ها و فاصله‌گذاری |
| `proposals/kokiri-review.json` | پیشنهادهای بازبینی دستی بخش کوکیری |
| `proposals/glossary-additions.json` | ۳۰ اصطلاح برای اضافه شدن به واژه‌نامه |
| `docs/review-kokiri.md` | گزارش بازبینی زبانی کوکیری |
| `web/` | صفحهٔ وب فارسی برای اعمال پچ BPS در مرورگر |
| `config/extra-terms.json` | اصطلاح‌های خارج از واژه‌نامه که چند شکل نوشتاری دارند |
| `config/spacing-allow.json` | جفت‌واژه‌هایی که هشدار نادرست می‌دادند |
| `reports/qa-report.md` | آخرین گزارش روی شاخهٔ `codex/ootfa-progress` |
| `docs/codex-tasks.md` | تسک‌های آماده برای Codex |
| `tests/` | آزمون‌ها (`python3 -m unittest discover -s tests`) |

## اجرا

فقط پایتون ۳.۱۰ یا بالاتر لازم است و وابستگی بیرونی ندارد.

```bash
# مسیر checkout مخزن ZELDA را بدهید
python3 -m ootfa_qa.lint ../zelda/translations/fa/*.json \
  --glossary ../zelda/translations/fa/glossary.json \
  --markdown reports/qa-report.md --json reports/qa-report.json

# نسخهٔ اصلاح‌شدهٔ بی‌خطر در پوشهٔ جدید (ورودی دست نمی‌خورد)
python3 -m ootfa_qa.lint ../zelda/translations/fa/*.json --fix-dir out/fixed-2026-10-27
```

اعمال پیشنهادها روی کپی (فقط وقتی متن فعلی دقیقاً برابر `old` باشد):

```bash
python3 -m ootfa_qa.apply_proposals ../zelda/translations/fa \
  proposals/consistency.json proposals/kokiri-review.json --out out/fa-proposed
# فقط یک نوع: --kind term  یا  --kind spacing  یا  --kind auto-safe  یا  --kind manual
```

کد خروج در صورت وجود «خطا» برابر ۱ است. با `--strict`، هشدارها هم باعث شکست می‌شوند تا بتوان از آن در CI استفاده کرد.

## قاعده‌ها

| سطح | قاعده | توضیح |
|---|---|---|
| خطا | `arabic-letter`، `arabic-digit` | ي/ك/ى و ارقام عربی |
| خطا | `zwnj-edge` | نیم‌فاصله کنار فاصله یا در لبهٔ متن |
| خطا | `duplicate-id` | شناسهٔ تکراری در یک فایل |
| هشدار | `mi-space`، `ha-space` | «می/نمی» و «ها/های» جدا از کلمه (خنده‌هایی مثل «ها ها» نادیده گرفته می‌شوند) |
| هشدار | `spacing-variant` | یک ترکیب به چند شکل، مثلاً «هیچ وقت» در کنار «هیچ‌وقت» |
| هشدار | `term-variant` | نام یا اصطلاحی که با واژه‌نامه یا `extra-terms` نمی‌خواند |
| هشدار | `latin-word`، `latin-punct`، `latin-digit` | متن یا علامت لاتین |
| هشدار | `double-space`، `space-before-punct` | فاصله‌گذاری |
| اطلاع | `long-segment` | قطعهٔ بلندتر از ۳۰ نویسه؛ **برآورد تقریبی است**. معیار قطعی، گزارش corpus-fit در مخزن اصلی است |
| اطلاع | `colloquial`، `latin-letter`، `empty-entry` | برای بازبینی دستی |

برچسب‌های آزمایشی شانزده‌شانزدهی مثل `01a1` عمداً نادیده گرفته می‌شوند.

`--fix-dir` فقط این موارد بی‌خطر را اصلاح می‌کند: حروف و ارقام عربی، نیم‌فاصلهٔ لبه، و «می/نمی». فاصله‌های ابتدا و انتهای قطعه حفظ می‌شوند، چون مرز کدهای کنترلی‌اند.

## آزمون‌ها

```bash
python3 -m unittest discover -s tests   # ابزار پایتون
node web/tests/test_bps.js              # پچ‌کنندهٔ وب
```

## مجوز

MIT

## گزارش جاشدن متن

- `reports/fit-report.md`: خلاصهٔ فارسی. ۱۰۸۹ پیام کامپایل شد و ۳۸۸ ردِ «۴ خط» از خودِ منبع می‌آیند.
- `reports/fit-report.json` و `reports/fit-unsupported.json`: فقط شناسه و عدد.
- `ootfa_qa/fit_report.py`: همین گزارش را روی ROM خودتان دوباره می‌سازد. به `src` مخزن ZELDA نیاز دارد.
- `proposals/layout-width.json`: کوتاه‌سازی اندازه‌گیری‌شده برای ۴ خطِ پهن‌تر از ۲۴۰px.
