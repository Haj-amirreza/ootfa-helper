# تسک‌های آماده برای Codex

هر تسک را جداگانه به Codex بدهید. همهٔ تسک‌ها با قواعد `AGENTS.md` در مخزن `ZELDA` سازگارند. خروجی‌های v1 و v2 دست نمی‌خورند و کار فقط روی شاخهٔ `codex/ootfa-progress` انجام می‌شود.

---

## تسک ۱: اعمال اصلاح‌های یکدستی (کم‌خطر، زود تمام می‌شود)

```text
docs/PROGRESS_FA.md و PROJECT_STATE.json را بخوان.
مخزن https://github.com/Haj-amirreza/ootfa-helper را در یک مسیر موقت clone کن (نه داخل مخزن ZELDA).
1. اجرا کن:
   python3 -m ootfa_qa.apply_proposals translations/fa \
     <helper>/proposals/consistency.json <helper>/proposals/kokiri-review.json --out /tmp/fa-proposed
   اسکریپت فقط وقتی تغییری اعمال می‌کند که متن فعلی دقیقاً برابر old باشد و ورودی را تغییر نمی‌دهد.
2. اگر موتور برای «START» توکن یا رفتار ویژه دارد، آن ۴ مورد را کنار بگذار
   (--kind spacing --kind auto-safe --kind manual و موارد term را جدا بررسی کن) و دلیلش را بنویس.
3. فایل‌های /tmp/fa-proposed را با translations/fa مقایسه کن (diff). اگر تعداد قطعه‌ها و
   کدهای کنترلی دست‌نخورده‌اند، آن‌ها را جایگزین کن.
4. اصطلاح‌های <helper>/proposals/glossary-additions.json را به translations/fa/glossary.json اضافه کن.
5. ootfa translation-check و همهٔ آزمون‌ها را اجرا کن. ROMهای v1 تا v0.4 را دوباره نساز.
   این تغییر فقط روی پیش‌نویس‌هاست. سپس checkpoint بگیر، commit کن و push کن.
```

## تسک ۲: افزودن کنترل کیفیت به آزمون‌های مخزن اصلی

```text
ابزار ootfa_qa/lint.py را از https://github.com/Haj-amirreza/ootfa-helper (مجوز MIT) به
scripts/qa_lint.py کپی کن و یک unittest بنویس که روی translations/fa/ اجرا شود و در صورت
«خطا» شکست بخورد. هشدارها فقط گزارش شوند. موتور و خروجی‌های v1، v2 و v3 دست نخورند.
```

## تسک ۳: گزارش دقیق جا نشدن متن (پیش‌نیاز کوتاه‌سازی ترجمه‌ها)

```text
از private/native-stream-v2/corpus-fit/ یک فایل عمومی بساز:
docs/fit-report.json با این قالب برای هر پیام ردشده
{id, reason, page, line, width_px, max_px, overflow_px}.
متن اصلی بازی را در آن نگذار؛ فقط شناسه و عدد بنویس. این فایل را commit کن تا ابزار کمکی
پیشنهاد کوتاه‌سازی دقیق بدهد.
```

## تسک ۴: v3، بخش اول (انتخاب‌ها)

```text
در src/ootfa/stream_v3.py و native/oot_v3/ فقط پشتیبانی از انتخاب دوگزینه‌ای و سه‌گزینه‌ای
(TWO_CHOICE / THREE_CHOICE) را اضافه کن. محل نشانگر انتخاب باید در RTL سمت راست باشد.
حدهای cache120، raw1280 و decoded200 حفظ شوند.
معیار تمام‌شدن:
(1) آزمون واحد کامپایلر و runtime
(2) ساخت ROM جدا با پیام‌های 0x1092 و 0x10A9
(3) مشاهدهٔ هر دو گزینه و جابه‌جایی نشانگر در Linux/Rice/4MB
(4) checkpoint
v2 را تغییر نده.
```

## تسک ۵: v3، بخش دوم (عدد، زمان و امتیاز)

```text
همان روال تسک ۴، برای درج‌های پویای عدد، زمان، امتیاز و روپیه. ترتیب ارقام در متن RTL
چپ‌به‌راست بماند و ارقام فارسی نمایش داده شوند. دست‌کم یک پیام فروشگاه و یک پیام تایمر را
داخل بازی ببین.
```

## تسک ۶: v3، بخش سوم (آیکون دکمه و آیکون آیتم)

```text
ادامهٔ کار شروع‌شدهٔ SHIFT / آیکون کنترلر / ITEM_ICON. معیار تمام‌شدن مثل تسک ۴.
پس از تمام شدن، شمار ۶۰۶ پیام «ویژگی پشتیبانی‌نشده» را دوباره حساب کن و در PROGRESS بنویس.
```

---

**ترتیب پیشنهادی:** ۱ و ۲ و ۳ را همین حالا بدهید، چون کوتاه و کم‌خطرند. بعد ۴ ← ۵ ← ۶.
