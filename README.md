# Yo'lovchi / Shofyor Telegram bot

## 1. Sozlash

Loyiha ichida `.env.example` faylidan nusxa olib, `.env` nomi bilan saqlang va o'z qiymatlaringizni kiriting:

```
BOT_TOKEN=SIZNING_BOT_TOKEN_BU_YERGA
ADMIN_ID=123456789
ADMIN_USERNAME=sizning_username
```

- `BOT_TOKEN` — @BotFather dan olinadi
- `ADMIN_ID` — @userinfobot orqali o'z Telegram ID'ingizni bilib oling
- `ADMIN_USERNAME` — @ belgisisiz, shofyorlar shu orqali sizga yozadi

`.env` fayli `bot.py` bilan bir papkada bo'lishi kerak.

## 2. O'rnatish (VPS'da)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 bot.py
```

Doim ishlab turishi uchun `systemd` service qilib qo'yish tavsiya etiladi, yoki `tmux`/`screen` ichida `python3 bot.py` qilib qoldiring.

## 2-b. GitHub + Railway orqali deploy qilish

**1) GitHub'ga joylash**

```bash
git init
git add .
git commit -m "Yo'lchiGo bot"
```

GitHub'da yangi (bo'sh) repository yarating, so'ng:

```bash
git remote add origin https://github.com/FOYDALANUVCHI_NOMI/REPO_NOMI.git
git branch -M main
git push -u origin main
```

`.env` va `bot.db` fayllari `.gitignore` tufayli GitHub'ga yuklanmaydi — bu to'g'ri, chunki token kabi maxfiy ma'lumotlar ochiq repoda bo'lmasligi kerak.

**2) Railway'da loyiha yaratish**

1. https://railway.app ga kiring, GitHub akkauntingiz bilan ro'yxatdan o'ting/kiring.
2. **New Project** → **Deploy from GitHub repo** → yuqorida yaratgan repo'ni tanlang.
3. Railway `requirements.txt` va `Procfile`ni avtomatik aniqlab, kerakli kutubxonalarni o'rnatadi va `python bot.py` buyrug'i bilan ishga tushiradi.

**3) Muhit o'zgaruvchilarini (environment variables) kiritish**

Loyiha sozlamalarida **Variables** bo'limiga o'ting va qo'shing:

| Nomi | Qiymati |
|---|---|
| `BOT_TOKEN` | @BotFather dan olingan token |
| `ADMIN_ID` | sizning Telegram ID'ingiz |
| `ADMIN_USERNAME` | @ belgisisiz username |
| `DB_PATH` | `/data/bot.db` |

**4) Ma'lumotlar bazasi uchun doimiy xotira (Volume)**

Railway'da har bir deploy'da fayl tizimi tozalanishi mumkin, shuning uchun `bot.db` yo'qolib qolmasligi uchun **Volume** ulash kerak:

1. Loyiha sozlamalarida **Volumes** → **New Volume**.
2. Mount path sifatida `/data` kiriting.
3. Yuqoridagi `DB_PATH=/data/bot.db` o'zgaruvchisi shu volume ichiga yozadi — shu bilan bot qayta ishga tushsa ham arizalar, statistika va yo'nalish-guruh bog'lanishlari saqlanib qoladi.

**5) Deploy va tekshirish**

Variables va Volume sozlangach, Railway avtomatik qayta deploy qiladi. **Deployments** bo'limidagi loglarda `Bot ishga tushdi...` yozuvini ko'rsangiz, bot ishlayapti. Telegramda botga `/start` yuborib tekshiring.

Keyinchalik kodga o'zgartirish kiritsangiz, shunchaki:

```bash
git add .
git commit -m "yangilanish"
git push
```

— Railway o'zgarishni avtomatik aniqlab, qayta deploy qiladi.

## 3. Guruhlarni ulash

Bot ikki xil guruh bilan ishlaydi:

**Standart guruh** — mos yo'nalish guruhi topilmagan barcha arizalar shu yerga tushadi:
1. Botni shu guruhga qo'shing va admin qiling.
2. Guruh ichida (admin akkaunt bilan) `/setgroup` buyrug'ini yuboring.

**Yo'nalish guruhlari** — masalan "Sirdaryo - Toshkent" kabi aniq yo'nalish uchun alohida guruh:
1. Botni o'sha guruhga qo'shing va admin qiling.
2. Guruh ichida: `/addroute Sirdaryo Toshkent` (birinchi so'z — qayerdan, ikkinchi — qayerga).
3. Endi aynan shu yo'nalishdagi (Sirdaryo → Toshkent) arizalar shu guruhga tushadi; boshqa barcha yo'nalishlar standart guruhga tushaveradi.

Qo'shimcha buyruqlar (shaxsiy chatda ham ishlaydi):
- `/routes` — barcha bog'langan yo'nalishlar ro'yxatini ko'rsatadi
- `/delroute Sirdaryo Toshkent` — bog'lanishni o'chiradi

Viloyat nomlarini `-viloyati`, `-shahri`, `-Respublikasi` qo'shimchalarisiz, oddiy shaklda yozing (masalan: `Sirdaryo`, `Toshkent`, `Farg'ona`, `Qoraqalpog'iston`). Katta-kichik harf va apostrof turi (`'`/`'`) muhim emas. Toshkent shahri va Toshkent viloyati ikkalasi ham bitta `Toshkent` kaliti sifatida hisoblanadi.

Ariza faqat mos guruhga (yo'nalish guruhi yoki topilmasa standart guruh) tushadi, admin shaxsiy chatiga yuborilmaydi.

## 3-b. Kuzatuv kanali (xavfsizlik uchun)

Botga shaxsiy chatda kimdir xabar (masalan telefon raqami) yozganda, o'sha xabar avtomatik ravishda sizning nazorat kanalingizga/guruhingizga ham forward qilinishi mumkin — bu yolg'on/begona raqam yozganlarni aniqlashda yordam beradi, chunki har bir forward qilingan xabar oldidan yuboruvchining **Telegram ID**si va ismi ko'rsatiladi.

1. Botni kanalga (yoki alohida nazorat guruhiga) admin sifatida qo'shing.
2. O'sha yerda `/setchannel` buyrug'ini yuboring.

**Eslatma:** haqiqiy (broadcast) kanalda ba'zan "anonim post" sababli buyruq yuboruvchi aniqlanmasligi mumkin. Shu sababli oddiy **yopiq guruh**dan foydalanish tavsiya etiladi (masalan "Bot monitoring" nomli shaxsiy guruh yaratib, botni shu yerga qo'shing).

## 3-c. Shubhali holatlar va foydalanuvchini bloklash

Agar bitta odam (bitta Telegram ID) ketma-ket **turli xil telefon raqamlar** yuborsa (standart: 3 tadan boshlab), bot avtomatik ravishda sizga (admin shaxsiy chatiga) ogohlantirish yuboradi — u yerda ID va barcha yuborilgan raqamlar ko'rsatiladi, shu bilan birga tayyor `/ban` buyrug'i ham beriladi.

Chegarani o'zgartirish uchun `.env` fayliga qo'shing (ixtiyoriy, standart qiymat 3):
```
SUSPICIOUS_PHONE_THRESHOLD=3
```

Foydalanuvchini bloklash/blokdan chiqarish (admin shaxsiy chatida):
- `/ban 123456789` — shu ID botdan foydalana olmay qoladi (`/start` bosganda rad javobi oladi)
- `/unban 123456789` — blokni bekor qiladi

## 4. Statistika

Botga shaxsiy chatda `/stats` buyrug'ini yuboring — quyidagilarni ko'rasiz:
- Nechta kishi /start bosgan
- Nechta kishi yo'lovchi / shofyor tanlagan
- Nechta ariza to'liq yakunlangan
- Odamlar aynan qaysi bosqichda (qayerdan/qayerga/telefon) to'xtab qolishgan

## 5. Ishlash mantig'i

- **Yo'lovchi**: qayerdan → qayerga (viloyat/tuman tanlash) → telefon raqami → ariza mos yo'nalish guruhiga (yoki topilmasa standart guruhga) yuboriladi
- **Shofyor**: to'g'ridan-to'g'ri adminning shaxsiy linki (`t.me/username`) yuboriladi, savollari bo'lsa o'sha yerdan yozadi

Ma'lumotlar `bot.db` (SQLite) faylida saqlanadi — server qayta ishga tushsa ham yo'qolmaydi.
