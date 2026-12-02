import hashlib
import io
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, UnidentifiedImageError

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(timeout=25000),
)

RECEIPT_CACHE = {}
INSIGHTS_CACHE = {}

MODELS_TO_TRY = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]

CATEGORIES = [
    "Храна и супермаркет",
    "Ресторанти и кафенета",
    "Транспорт и гориво",
    "Битови сметки и наем",
    "Забавление и свободно време",
    "Здраве и аптека",
    "Пазаруване и дрехи",
    "Други",
]


def generate_with_fallback(contents):
    """Опитва да извика AI модела; при грешка преминава към следващия модел."""
    last_error = None
    for model_name in MODELS_TO_TRY:
        try:
            return client.models.generate_content(
                model=model_name,
                contents=contents,
            )
        except Exception as e:
            print(f"Моделът {model_name} не успя ({e}), пробваме следващия...")
            last_error = e
    raise last_error


def categorize_expense(title: str) -> str:
    """Определя категория само по името на разхода."""
    prompt = f"""
    Определи най-подходящата категория за следния разход: "{title}".
    Избери ТОЧНО ЕДНА категория от този списък: {", ".join(CATEGORIES)}.
    Върни само името на категорията, без никакъв друг текст.
    """
    try:
        response = generate_with_fallback(prompt)
        category = (response.text or "").strip()
        return category if category in CATEGORIES else "Други"
    except Exception as e:
        print(f"Грешка при категоризация: {e}")
        return "Други"


def analyze_receipt(image_bytes: bytes) -> dict:
    """Извлича магазин, сума, дата и категория от снимка на касова бележка."""
    image_hash = hashlib.sha256(image_bytes).hexdigest()
    if image_hash in RECEIPT_CACHE:
        print("[OCR] Върнато от кеша за 0.01 сек.")
        return RECEIPT_CACHE[image_hash]

    if not API_KEY:
        raise RuntimeError("Липсва GEMINI_API_KEY в конфигурацията на сървъра.")

    t0 = time.time()

    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.verify()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        image.thumbnail((1024, 1024))

        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=75, optimize=True)
        compressed_bytes = buffer.getvalue()
    except UnidentifiedImageError:
        raise ValueError("Каченият файл не е валидно изображение.")
    except Exception:
        raise ValueError("Изображението е повредено или не може да бъде прочетено.")

    image_part = types.Part.from_bytes(data=compressed_bytes, mime_type="image/jpeg")

    prompt = (
        f'Извлечи от касовата бележка JSON обект с ключове: '
        f'"title" (име на търговеца/магазина), "amount" (крайна сума като число), '
        f'"date" (YYYY-MM-DD), '
        f'"category" (ТОЧНО една от: {", ".join(CATEGORIES)}). '
        f'Ако снимката не е касова бележка или няма сума, върни {{"title": "", "amount": 0}}.'
    )

    last_error = None
    for model_name in MODELS_TO_TRY:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[image_part, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            parsed = json.loads(response.text)

            if isinstance(parsed, list):
                parsed = parsed[0] if len(parsed) > 0 and isinstance(parsed[0], dict) else {}

            if not isinstance(parsed, dict):
                raise ValueError(
                    "Не успях да разпозная касова бележка на снимката. Качи ясна снимка на фискален бон."
                )

            title = str(parsed.get("title") or "").strip()
            try:
                amount = float(parsed.get("amount"))
            except (TypeError, ValueError):
                amount = 0.0

            if not title or amount <= 0:
                raise ValueError(
                    "На снимката не беше разпозната валидна касова бележка със сума. Качи снимка на бележка."
                )

            category = parsed.get("category")
            if category not in CATEGORIES:
                category = "Други"

            result = {
                "title": title,
                "amount": round(amount, 2),
                "date": parsed.get("date"),
                "category": category,
            }

            RECEIPT_CACHE[image_hash] = result
            print(f"[OCR] Модел {model_name} отговори за {time.time() - t0:.2f} сек.")
            return result

        except ValueError:
            raise
        except Exception as e:
            last_error = str(e)
            print(f"[OCR] {model_name} не успя за {time.time() - t0:.2f} сек.: {e}")
            continue

    error_text = (last_error or "").lower()
    if "api_key" in error_text or "401" in error_text or "403" in error_text:
        raise RuntimeError("Невалиден или блокиран API ключ за Gemini.")
    if any(code in error_text for code in ("503", "504", "unavailable", "deadline", "429")):
        raise RuntimeError("AI услугата е временно претоварена. Опитай отново след малко.")
    raise ValueError("Не успяхме да разчетем касовата бележка. Опитай с по-ясна снимка.")


def generate_spending_insights(habits_data: dict) -> dict:
    """Генерира AI анализ на навиците на харчене и 3 практични съвета на български."""
    if habits_data["transaction_count"] == 0:
        return {
            "summary": f"Няма записани разходи за {habits_data['month']}.",
            "top_habit": "Добави първите си разходи или сканирай бележка, за да получиш анализ.",
            "tips": [],
        }

    data_str = json.dumps(habits_data, ensure_ascii=False, sort_keys=True)
    cache_key = hashlib.sha256(data_str.encode("utf-8")).hexdigest()
    if cache_key in INSIGHTS_CACHE:
        print("[INSIGHTS] Върнато от кеша за 0.01 сек.")
        return INSIGHTS_CACHE[cache_key]

    prompt = (
        "Ти си личен финансов асистент в приложението SpendWise AI. "
        "Всички суми са в евро (€) — използвай САМО евро (€), никога лева (лв.). "
        "Анализирай следните месечни данни за разходите на потребителя и върни САМО валиден JSON "
        'с ключове: "summary" (кратко обобщение от 1-2 изречения на български), '
        '"top_habit" (най-отчетливият навик на харчене в 1 изречение) и '
        '"tips" (списък с точно 3 кратки, конкретни съвета за спестяване на български). '
        f"Данни: {data_str}"
    )

    if API_KEY:
        for model_name in MODELS_TO_TRY:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.3,
                    ),
                )
                result = json.loads(response.text)
                if isinstance(result, dict):
                    INSIGHTS_CACHE[cache_key] = result
                    return result
            except Exception as e:
                print(f"[INSIGHTS] {model_name} не успя: {e}")
                continue

    status_text = (
        f"Надвишил си месечния си бюджет с {abs(habits_data['remaining']):.2f} €."
        if habits_data.get("is_exceeded") and habits_data.get("remaining") is not None
        else f"Общо си похарчил {habits_data['total_spent']:.2f} € в {habits_data['transaction_count']} покупки."
    )

    categories = habits_data.get("categories") or []
    if categories:
        top_cat = categories[0]
        top_habit_text = (
            f"Най-голям дял има категория „{top_cat['category']}“ — "
            f"{top_cat['percentage']}% ({top_cat['total']:.2f} €)."
        )
        first_tip = (
            f"Прегледай покупките си в „{top_cat['category']}“ — намаляване с 15% "
            f"ще ти спести {top_cat['total'] * 0.15:.2f} €."
        )
    else:
        top_habit_text = "Няма достатъчно данни по категории за открояване на водещ навик."
        first_tip = "Добавяй разходите си редовно по категории, за да виждаш по-точни препоръки."

    return {
        "summary": status_text,
        "top_habit": top_habit_text,
        "tips": [
            first_tip,
            f"Средният ти разход на покупка е {habits_data['average_expense']:.2f} €. Планирай по-големите покупки предварително.",
            "Следи редовно оставащия бюджет, за да избегнеш импулсивни харчове в края на месеца.",
        ],
    }