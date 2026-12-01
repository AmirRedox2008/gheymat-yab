<div dir="rtl">

# قیمت‌یاب (Ghimat-Yab)

یه سرویس کوچیک که قیمت پنج دارایی رو هر یک دقیقه می‌گیره و نگه می‌داره: بیت‌کوین و اتریوم از CoinGecko، دلار و طلای ۱۸ عیار و سکه امامی از TGJU. روی قیمت‌ها اندیکاتورهای تکنیکال حساب می‌کنه (SMA 20/50 و RSI 14 و نوسان ۳۰ روزه)، سیستم هشدار قیمت داره، و خروجی رو هم JSON می‌ده هم نمودار PNG. یک داشبورد Vue 3 هم داره که همین APIها رو مصرف می‌کنه.

بک‌اند رو برای تمرین روی یه استک کامل پایتون ساختم: FastAPI و SQLAlchemy 2 و pandas و matplotlib و یه اسکرپر با BeautifulSoup، همه توی یه برنامه‌ی واحد. فرانت هم Vue 3 + Chart.js با Vite. روی پایتون ۳.۱۲ و Node ۲۴ تست شده.

## اسکرین‌شات‌ها

داشبورد Vue — کارت‌های قیمت با اسپارک‌لاین، نمودار تعاملی قیمت/میانگین/RSI و مدیریت هشدارها:

![داشبورد Vue](screenshots/dashboard-vue.png)

مستندات تعاملی که FastAPI خودش از روی کد می‌سازه:

![Swagger UI](screenshots/docs-swagger.png)

این هم یکی از endpointها اجراشده با پاسخ واقعی سرور (تاریخچه BTC به مدت ۷ روز):

![اجرای endpoint تاریخچه](screenshots/history-executed.png)

ثبت یه هشدار با POST — «دلار بالاتر از ۳۰۰ هزار تومان»:

![ثبت هشدار](screenshots/alert-created.png)

نمودار قیمت + میانگین متحرک + پنل RSI، مستقیم از `/api/chart/{symbol}.png`:

![نمودار بیت‌کوین](screenshots/chart-btc-90d.png)

![نمودار طلا](screenshots/chart-gold-60d.png)

و خروجی خام `/api/overview` — قیمت زنده همه دارایی‌ها به‌علاوه اسپارک‌لاین:

![خروجی overview](screenshots/overview-json.png)

## اجرا

```bash
python -m venv .venv
source .venv/bin/activate      # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

هیچ تنظیمی لازم نیست؛ بدون `.env` هم با SQLite بالا میاد. بعدش:

- مستندات: `http://localhost:8000/docs`
- وضعیت بازار: `http://localhost:8000/api/overview`
- نمودار بیت‌کوین: `http://localhost:8000/api/chart/BTC.png?days=90`

### داشبورد Vue (اختیاری)

پوشه `frontend` یه داشبورد Vue 3 + Chart.js هست که از همین endpointها استفاده می‌کنه؛ تو یک ترمینال دیگه:

```bash
cd frontend
npm install
npm run dev
```

روی `http://localhost:5173` باز می‌شه. Vite در حالت dev هر چیزی با مسیر `/api` رو به پورت ۸۰۰۰ پروکسی می‌کنه، پس نه CORS لازمه نه تنظیم اضافه. برای خروجی نهایی هم `npm run build`.

## دو نکته درباره منبع داده

- قیمت‌های زنده از CoinGecko و `call.tgju.org/ajax.json` میاد. اگه منابع در دسترس نبودن برنامه نمی‌میره: بر اساس آخرین قیمت یه گام تصادفی کوچیک ثبت می‌شه و `mode` توی پاسخ می‌شه `demo` به جای `live`. عمداً این‌طوری نوشتم که یه قطعی کوتاه منبع، سرویس رو از کار نندازه.
- اولین اجرا، برای هر دارایی یه تاریخچه ۱۲۰ روزه با random walk و numpy می‌سازه — طوری که دقیقاً روی قیمت زنده فعلی بشینه. دلیلش اینه که نمودارها و اندیکاتورها از روز اول پر باشن و لازم نباشه چهار ماه صبر کنی تا داده جمع شه. پس داده تاریخی شبیه‌سازیه؛ فقط قیمت‌هایی که بعد از راه‌اندازی ثبت می‌شن واقعی‌ان.

## endpointها

| مسیر | کار |
| --- | --- |
| `GET /api/overview` | قیمت لحظه‌ای همه دارایی‌ها + اسپارک‌لاین |
| `GET /api/history/{symbol}?days=30` | تاریخچه + SMA20/50 + RSI14 برای هر نقطه |
| `GET /api/chart/{symbol}.png?days=90` | نمودار PNG با matplotlib |
| `POST /api/refresh` | رفرش دستی قیمت‌ها |
| `GET /api/alerts` — `POST /api/alerts` — `DELETE /api/alerts/{id}` | مدیریت هشدارهای قیمت |

هشدار یعنی یه شرط ساده مثل «دلار بالاتر از X» یا «بیت‌کوین پایین‌تر از Y» که توی دیتابیس ذخیره می‌شه و بعد از هر رفرش چک می‌شه؛ اگه برقرار باشه `triggered` می‌شه و توی پاسخ همون رفرش برمی‌گرده.

## ساختار پروژه

```
app/
├── main.py        مسیرها + lifespan + scheduler
├── config.py      تنظیمات با pydantic-settings (پیشوند GHIMAT_)
├── database.py    engine و session و dependency
├── models.py      مدل‌های SQLAlchemy: Asset، PricePoint، Alert، Meta
├── schemas.py     Pydantic v2 برای ورودی و خروجی
├── indicators.py  SMA/EMA/RSI/نوسان با pandas
├── sources.py     CoinGecko + tgju + حالت آفلاین
├── services.py    seed، رفرش، ارزیابی هشدار
├── charting.py    نمودار matplotlib → PNG
└── scraper.py     اسکرپ bs4 صفحه tgju به‌عنوان جایگزین API

frontend/
├── vite.config.js پروکسی /api به پورت ۸۰۰۰
└── src/
    ├── api.js         کلاینت fetch برای همه endpointها
    ├── format.js      اعداد فارسی، درصد، تاریخ
    ├── App.vue        چیدمان کلی + رفرش خودکار هر یک دقیقه
    └── components/
        ├── AssetCard.vue    کارت هر دارایی با تغییر ۲۴ ساعت
        ├── Sparkline.vue    نمودار کوچک SVG روی کارت‌ها
        ├── PriceChart.vue   قیمت + SMA20/50 با Chart.js
        ├── RsiChart.vue     پنل RSI با خطوط اشباع ۳۰/۷۰
        └── AlertsPanel.vue  فرم و لیست هشدارها
```

چند تصمیمی که موقع کد زدن گرفتم و شاید بد نباشه بگم:

- **RSI** رو با هموارسازی وایلدر (`ewm(alpha=1/period)`) پیاده کردم، نه نسخه ساده‌شده میانگین متحرک؛ فرمول کتابی همونه و اختلافش با خروجی TradingView خیلی کمتره.
- **seed با numpy** به‌جای حلقه پایتونی: `np.random.default_rng` با seed ثابت بر اساس نماد، تا هر بار اجرا یه دیتای متفاوت نسازه.
- **اسکرپر** (`scraper.py`) الان توی مسیر اصلی استفاده نمی‌شه و به‌عنوان جایگزین آماده‌ست؛ اگه یه روز API جیسون tgju از دسترس خارج شد، HTML صفحه با `data-symbol` پارس می‌شه.

## اتصال به PostgreSQL

```env
GHIMAT_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/ghimat_yab
```

درایور: `pip install "psycopg[binary]"`. جدول‌ها فعلاً با `create_all` ساخته می‌شن؛ برای محیط واقعی Alembic لازمه (توی لیست پایینه).

## کارهایی که مونده

- Selenium برای صفحاتی که به ربات حساس‌ان: اول صفحه با Selenium باز بشه، بعد HTML به همون `_parse_html` داده شه
- Alembic به‌جای `create_all`
- بات تلگرام برای ارسال هشدارهای فعال‌شده
- WebSocket برای پوش لحظه‌ای به‌جای polling
- Dockerfile و docker-compose با سرویس PostgreSQL

---

قیمت‌ها صرفاً جهت اطلاعه و توصیه سرمایه‌گذاری نیست.

</div>
