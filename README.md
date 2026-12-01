# SpendWise AI — Интелигентна система за управление на лични финанси

[![Live Demo](https://img.shields.io/badge/Live%20App-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://spendwise-ai-frontend1.vercel.app/)
[![Backend API](https://img.shields.io/badge/API%20Docs-Render%20%2F%20Swagger-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://spendwise-ai-api.onrender.com)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini%20AI-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

SpendWise AI е full-stack уеб приложение за проследяване на личния бюджет и анализ на разходните навици, задвижвано от мултимодален изкуствен интелект. Проектът е създаден с цел да премахне ръчното въвеждане на данни при ежедневните покупки — потребителят снима касова бележка (включително смачкана или заснета под ъгъл), а системата автоматично извлича търговеца, общата сума в евро (€), датата и категорията за под 2 секунди.

> Академичен контекст: Разработено в екип от двама души в рамките на **Клуб по роботика към Технически университет – София** като завършен софтуерен продукт (от проектиране на базата данни и REST API до облачен деплоймънт).

---

## Демо и изглед от приложението

* **Живо приложение (Frontend):** https://spendwise-ai-api.onrender.com
* **Интерактивна API документация (Swagger UI):** https://spendwise-ai-frontend1.vercel.app/

| Табло за управление, бюджет и AI OCR скенер | Динамични графики и AI финансов анализ |
| :---: | :---: |
| ![Табло и сканиране](screenshots/dashboard.png) | ![Графики и AI съвети](screenshots/charts.png) |

---

## Основни функционалности

* **AI сканиране на касови бележки (Multimodal Vision OCR):** Използва **Google Gemini Vision** вместо класически regex/Tesseract пайплайни, което позволява коректно разчитане на реални български фискални бонове дори при гънки, наклон или нестандартни шрифтове.
* **Автоматична категоризация на български език:** Класифицира покупките в 8 фиксирани категории както при сканиране на бележка, така и при ръчно въвеждане.
* **Контрол на месечния бюджет (€):** Задаване на лимит по месеци (`YYYY-MM`), изчисляване на оставащ баланс в реално време и автоматичен флаг при превишаване (`is_exceeded`).
* **Аналитика по категории и времеви периоди:** Интерактивни визуализации с **Chart.js** за разпределението по категории и хронологично групиране по дни, седмици и месеци.
* **Персонализирани AI финансови съвети:** Агрегира месечните транзакции чрез SQL и генерира кратък финансов отчет на български с водещия навик на харчене и 3 конкретни препоръки.

---

## Архитектура и инженерни решения

Системата е изградена като **Monorepo** с ясно разделение между клиентската и сървърната част и автоматичен CI/CD деплоймънт през GitHub към **Vercel** (Frontend) и **Render** (Backend):

```text
SpendWise-AI/
├── backend/                # Python FastAPI REST API, SQLite БД и AI модул
│   ├── main.py             # API маршрути, CORS конфигурация и HTTP валидации
│   ├── database.py         # Релационна SQLite схема, CRUD и SQL агрегации
│   ├── ai_service.py       # Multimodal OCR, компресия, кеширане и fallback логика
│   ├── requirements.txt    # Зависимости на сървърната среда
│   └── .env.example        # Шаблон за променливите на средата
├── frontend/               # Адаптивен SPA интерфейс (HTML5, CSS3, Vanilla JS, Chart.js)
├── screenshots/            # Визуални материали за документацията
└── .gitignore
