# 🕵️‍♂️ Smart Lead Finder (AI-Powered B2B Engine)

این پروژه یک موتور هوشمند بازاریابی و فروش است که با استفاده از **Google Gemini AI** و **Google Maps**، مشتریان بالقوه، پروژه‌های در حال ساخت و شرکای تجاری را در هر شهری از جهان پیدا می‌کند.

## ✨ ویژگی‌ها

* **تشخیص هوشمند بیزینس:** با گرفتن آدرس سایت شما، می‌فهمد چه محصولی می‌فروشید (مثلاً میکروسمنت یا مبلمان).
* **شکارچی پروژه‌ها (Project Hunter):** پیدا کردن پروژه‌های ساختمانی فعال (بزرگ، متوسط، کوچک) در شهر هدف.
* **شکارچی مدیران (Decision Maker Hunter):** پیدا کردن نام مدیرعامل، مدیر خرید یا مدیر پروژه از لینکدین.
* **ذخیره‌سازی ابری:** ارسال خودکار نتایج به Google Sheets با تب‌بندی تاریخ‌دار.
* **ضد تحریم:** طراحی شده برای کار با VPN و عبور از محدودیت‌های گوگل.

## 🚀 نحوه نصب و اجرا

1. مخزن را کلون کنید:
   ```bash
   git clone https://github.com/hravd/SmartLeadFinder.git
   cd SmartLeadFinder
   ```

2. کتابخانه‌ها را نصب کنید:
   ```bash
   pip install google-generativeai requests beautifulsoup4 python-dotenv gspread oauth2client pandas
   ```

3. فایل `.env` را بسازید و کلیدهای API خود را وارد کنید.

4. فایل `service_account.json` (مربوط به گوگل شیت) را در پوشه پروژه قرار دهید.

5. برنامه را اجرا کنید:
   ```bash
   python3 main.py
   ```

## 🛠 تکنولوژی‌ها
* Python 3.x
* Google Gemini 1.5 Flash & Pro
* Google Places API (New)
* Google Custom Search JSON API
* Google Sheets API

---
*Developed by Hamidreza Amirivahid*
