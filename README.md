# ThoughtBridge

**Think Naturally. Prompt Intelligently.**

Brand: `XWORAZM | AI-Assisted Software Developer`
License: MIT (Copyright © 2026 XWORAZM)

ThoughtBridge turns scattered, incomplete, informal, sometimes contradictory
English or Persian thoughts into structured, high-quality, provider-portable
prompts through a five-stage workflow:

1. **Thought Input** — free text; no template is forced.
2. **Intent Understanding** — objective, expected outcome, context, requirements,
   constraints, preferences, missing information, contradictions.
3. **Intelligent Clarification** — one focused question at a time, skippable,
   remembered in-session, stops when there is enough to proceed.
4. **Prompt Engineering** — only relevant sections are included; the original
   intention is preserved; nothing is invented.
5. **Final Prompt** — a portable prompt plus structure notes, assumptions and a
   Copy Prompt button.

Two modes: **Quick** (fast, no questions) and **Deep Thinking** (asks clarifying
questions). Bilingual UI: English + Persian (FA). MIT licensed.

---

## Two implementation modes

| | Basic Mode (default) | AI Mode (optional) |
|---|---|---|
| How it works | Rule-based keyword / pattern matching | Hugging Face Inference API adapter |
| Needs credentials | None | `HF_API_TOKEN` / `THOUGHTBRIDGE_HF_TOKEN` |
| Semantics | Pattern matching only — never claims to understand meaning | Model-dependent |
| Availability | Always available, offline | Falls back to Basic Mode if no token is configured |

Basic Mode is the default and works offline with no API key. AI Mode is opt-in:
credentials are read from environment variables **only** — never hardcoded,
never committed, never printed.

---

## Install and run

```bash
cd /path/to/ThoughtBridge

python -m pip install -r requirements.txt

# Launch the Gradio dashboard (default port 7860)
python app.py

# CLI fallback (no Gradio / headless)
echo "Write a short proposal about..." | python app.py
```

Environment variables:

- `THOUGHTBRIDGE_MODE` — `quick` or `deep` (default `auto`)
- `THOUGHTBRIDGE_LANGUAGE` — `en`, `fa`, or `auto` (default `auto`)
- `HF_API_TOKEN` or `THOUGHTBRIDGE_HF_TOKEN` — enables AI Mode
- `THOUGHTBRIDGE_HF_MODEL` — model id for AI Mode (default `HuggingFaceH4/zephyr-7b-beta`)

---

## Project structure

```
ThoughtBridge/
├── app.py                      # Gradio dashboard + CLI fallback
├── requirements.txt            # gradio>=4.44,<6 ; pytest>=8.0
├── LICENSE                     # MIT
├── README.md                   # this file (English + Persian)
├── thoughtbridge/
│   ├── __init__.py             # public API
│   ├── models.py               # Intent, Question, SessionState, PromptPlan
│   ├── config.py               # env-driven mode / HF settings
│   ├── session.py              # in-memory session state (no persistence)
│   ├── basic/
│   │   ├── extract.py          # rule-based intent extraction (EN/FA)
│   │   ├── clarify.py          # one-question-at-a-time engine
│   │   └── compose.py          # conservative prompt composer
│   └── ai/
│       ├── base.py             # provider protocol
│       ├── hf.py               # Hugging Face Inference adapter
│       └── prompts.py          # system / task templates
├── tests/                      # pytest suite (EN/FA + edge cases)
└── assets/preview.svg          # placeholder preview image
```

---

## Design decisions (honest limitations)

- **Basic Mode has no genuine semantic understanding.** It is rule-based pattern
  matching. It reliably surfaces keywords and structure but does not reason.
- **Persian support** covers common keywords and RTL rendering; it is not a full
  Persian language model.
- **No persistence.** Thoughts and prompts live in this session only; nothing is
  written to disk. External AI calls happen only if you configure a Hugging Face
  token.
- **No invented facts.** The composer includes only sections backed by collected
  information; missing information is listed as assumptions, never invented.
- **Scope.** No authentication, database, accounts, payments, or external
  integrations in the MVP.

This project is intentionally **not** published to Hugging Face Spaces.
`demo.launch()` is never called with `share=True`.

---

## License

MIT License — see `LICENSE`.

Copyright (c) 2026 XWORAZM | AI-Assisted Software Developer.

---

<div dir="rtl">

# ThoughtBridge

**به‌صورت طبیعی فکر کنید. هوشمندانه پرامپت بسازید.**

برند: `XWORAZM | توسعه‌دهنده نرم‌افزار با کمک هوش مصنوعی`
مجوز: MIT (حق نشر © ۲۰۲۶ XWORAZM)

ThoughtBridge فکرهای پراکنده، ناقص، غیررسمی و گاهی متناقض به زبان انگلیسی یا
فارسی را در قالب یک گردش‌کار پنج‌مرحله‌ای به پرامپت‌های ساختاریافته، باکیفیت و
قابل‌استفاده در ارائه‌دهنده‌های مختلف تبدیل می‌کند:

۱. **ورود فکر** — متن آزاد؛ هیچ قالبی تحمیل نمی‌شود.
۲. **درک نیت** — هدف، نتیجه مورد انتظار، زمینه، نیازها، محدودیت‌ها، ترجیح‌ها،
   اطلاعات ناقص و تناقض‌ها.
۳. **پرسش هوشمند** — هر بار یک پرسش متمرکز، قابل رد کردن، با به‌خاطر سپردن در
   همان نشست، و توقف زمانی که اطلاعات کافی باشد.
۴. **مهندسی پرامپت** — فقط بخش‌های مرتبط گنجانده می‌شود؛ نیت اصلی حفظ می‌شود و
   هیچ چیزی از خود ساخته نمی‌شود.
۵. **پرامپت نهایی** — پرامپت قابل‌حمل به همراه توضیح ساختار، فرض‌ها و دکمه
   کپی پرامپت.

دو حالت: **سریع** (بدون پرسش) و **فکر عمیق** (با پرسش‌های توضیحی).
رابط کاربری دوزبانه: انگلیسی + فارسی. مجوز MIT.

---

## دو حالت اجرا

| | حالت پایه (پیش‌فرض) | حالت هوش مصنوعی (اختیاری) |
|---|---|---|
| نحوه کار | تطبیق کلیدواژه و الگو بر پایه قوانین | اتصال به Hugging Face Inference API |
| نیاز به اعتبارنامه | ندارد | `HF_API_TOKEN` یا `THOUGHTBRIDGE_HF_TOKEN` |
| درک معنا | فقط تطبیق الگو؛ هرگز ادعای درک معنا نمی‌کند | وابسته به مدل |
| دسترس‌پذیری | همیشه و به‌صورت آفلاین در دسترس | در صورت نبود توکن به حالت پایه بازمی‌گردد |

حالت پایه پیش‌فرض است و بدون کلید API و به‌صورت آفلاین کار می‌کند. حالت هوش
مصنوعی اختیاری است و اعتبارها فقط از متغیرهای محیطی خوانده می‌شوند — هرگز در کد
نوشته نمی‌شوند، هرگز commit نمی‌شوند و هرگز چاپ نمی‌شوند.

---

## نصب و اجرا

```bash
cd /مسیر/ThoughtBridge

python -m pip install -r requirements.txt

# اجرای داشبورد Gradio (پورت پیش‌فرض ۷۸۶۰)
python app.py

# حالت جایگزین خط فرمان (بدون Gradio)
echo "Write a short proposal about..." | python app.py
```

متغیرهای محیطی:

- `THOUGHTBRIDGE_MODE` — مقدار `quick` یا `deep` (پیش‌فرض `auto`)
- `THOUGHTBRIDGE_LANGUAGE` — مقدار `en`، `fa` یا `auto` (پیش‌فرض `auto`)
- `HF_API_TOKEN` یا `THOUGHTBRIDGE_HF_TOKEN` — فعال‌سازی حالت هوش مصنوعی
- `THOUGHTBRIDGE_HF_MODEL` — شناسه مدل (پیش‌فرض `HuggingFaceH4/zephyr-7b-beta`)

---

## ساختار پروژه

```
ThoughtBridge/
├── app.py                      # داشبورد Gradio و حالت خط فرمان
├── requirements.txt            # gradio>=4.44,<6 ; pytest>=8.0
├── LICENSE                     # MIT
├── README.md                   # همین فایل (انگلیسی + فارسی)
├── thoughtbridge/
│   ├── __init__.py             # رابط عمومی
│   ├── models.py               # Intent, Question, SessionState, PromptPlan
│   ├── config.py               # تنظیمات محیطی و حالت هوش مصنوعی
│   ├── session.py              # وضعیت نشست فقط در حافظه (بدون ذخیره‌سازی)
│   ├── basic/
│   │   ├── extract.py          # استخراج نیت بر پایه قوانین (انگلیسی/فارسی)
│   │   ├── clarify.py          # موتور پرسش یک‌به‌یک
│   │   └── compose.py          # سازنده محافظه‌کار پرامپت
│   └── ai/
│       ├── base.py             # قرارداد ارائه‌دهنده
│       ├── hf.py               # اتصال به Hugging Face
│       └── prompts.py          # قالب‌های سیستمی و وظیفه
├── tests/                      # مجموعه pytest (انگلیسی/فارسی و حالت‌های خاص)
└── assets/preview.svg          # تصویر پیش‌نمایش
```

---

## تصمیم‌های طراحی (محدودیت‌های صریح)

- **حالت پایه درک معنایی واقعی ندارد.** بر پایه تطبیق قوانین است؛ کلیدواژه‌ها و
  ساختار را به‌خوبی پیدا می‌کند اما استدلال نمی‌کند.
- **پشتیبانی فارسی** شامل کلیدواژه‌های رایج و نمایش راست‌به‌چپ است؛ یک مدل
  زبانی کامل فارسی نیست.
- **بدون ذخیره‌سازی.** فکر و پرامپت فقط در همین نشست می‌ماند؛ چیزی روی دیسک
  نوشته نمی‌شود. فراخوانی سرویس خارجی فقط در صورت تنظیم توکن Hugging Face انجام
  می‌شود.
- **بدون ساختن واقعیت.** تنها بخش‌هایی گنجانده می‌شوند که پشتوانه اطلاعاتی دارند؛
  اطلاعات ناقص به‌عنوان فرض ثبت می‌شود، نه اختراع.
- **محدوده.** در نسخه اولیه هیچ احراز هویت، پایگاه داده، حساب کاربری، پرداخت یا
  یکپارچه‌سازی خارجی وجود ندارد.

این پروژه به‌صورت عمدی در **Hugging Face Spaces منتشر نشده است.** در `app.py`
تابع `demo.launch()` هرگز با `share=True` فراخوانی نمی‌شود.

---

## مجوز

مجوز MIT — به فایل `LICENSE` مراجعه کنید.

حق نشر © ۲۰۲۶ XWORAZM | توسعه‌دهنده نرم‌افزار با کمک هوش مصنوعی.

</div>
