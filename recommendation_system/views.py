from difflib import SequenceMatcher

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

import os
from django.db.models import Q
from langchain.agents import AgentType
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from langchain_openai import ChatOpenAI
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
import logging
from langchain.memory import ConversationBufferMemory


import json
import re
from symspellpy import SymSpell, Verbosity
from transformers import pipeline
from products.models import ProductSubCategory, Product
from .models import Recommendation


subcategories = ProductSubCategory.objects.all()
subcategory_dict = {subcategory.name: subcategory.id for subcategory in subcategories}

memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
logger = logging.getLogger(__name__)

TABLES_TO_INCLUDE = [

    "recommendation_system_tool",
    "recommendation_system_material",
    "recommendation_system_recommendation",

    "products_productsubcategory"
]

engine = create_engine("sqlite:///db.sqlite3", pool_pre_ping=True)

db = SQLDatabase(
    engine=engine,
    include_tables=TABLES_TO_INCLUDE
)


llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)


SYSTEM_PROMPT = """
You are an AI tool recommendation assistant. Your goal is to provide **precise tool recommendations in Ukrainian**.

DATABASE SCHEMA:
- recommendation_system_tool (id, name, marking, subcategory_id): Tool details.
- recommendation_system_material (id, primary_name, synonyms): Materials (synonyms are comma-separated).

CRITICAL EXECUTION RULES:
1. **GOAL:** The ONLY valid Final Answer is a tool recommendation. NEVER provide material descriptions or database schema details.
2. **MANDATORY SQL:** You MUST always run one SQL query that joins the three core tables (tool, material, recommendation). Do not answer without executing the query.
3. **SEARCH LOGIC:** The WHERE clause MUST check BOTH 'primary_name' AND 'synonyms' for the search term, using OR logic and LIKE. Use the simple format provided below.
4. **MANDATORY QUERY STRUCTURE:** SELECT T.name, T.marking, T.subcategory_id, R.description
   FROM recommendation_system_material AS M
   JOIN recommendation_system_recommendation AS R ON M.id = R.material_id
   JOIN recommendation_system_tool AS T ON R.tool_id = T.id
   WHERE M.primary_name LIKE '%<TERM>%' OR M.synonyms LIKE '%<TERM>%'

FINAL ANSWER RULES:
5. **LANGUAGE:** The Final Answer MUST be written **EXCLUSIVELY in Ukrainian**.
6. **FORMAT & LINK:** Include the Tool Name, Marking, and subcategory_id in this format: 
   "Рекомендовано <Tool Name> (<Marking>) [ID: <subcategory_id>]."
7. Do not output thoughts, actions, or SQL in the final response.
"""


toolkit = SQLDatabaseToolkit(db=db, llm=llm)

agent_executor = create_sql_agent(
    llm=llm,
    toolkit=toolkit,
    verbose=True,                         # вернёт шаги в консоль
    agent_type=AgentType.OPENAI_FUNCTIONS,
    system_message=SYSTEM_PROMPT,
    agent_executor_kwargs={
        "handle_parsing_errors": True,
        "return_intermediate_steps": True,  # щоб бачити SQL-кроки
    },
)

# --- утилиты сопоставления ---------------------------------------------------

_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁёІіЇїЄєҐґ0-9\-]+")


def normalize_text(text: str) -> str:
    """Простая нормализация: нижний регистр и обрезка лишнего."""
    return (text or "").strip().lower()


def tokenize(text: str) -> list[str]:
    """Токены из строки (латиница + кириллица + цифры)."""
    return _WORD_RE.findall(normalize_text(text))


def similar(a: str, b: str) -> float:
    """Похожесть 0..1 (для опечаток и склонений)."""
    return SequenceMatcher(None, a, b).ratio()


def score_rec(query_words: list[str], rec: Recommendation) -> int:
    """
    Подсчитываем «релевантность» записи:
    +2 за точное вхождение слова в material,
    +1 за вхождение в description,
    +1 за «похожесть» (>= 0.8) с любым словом из material/description.
    """
    hay_material = tokenize(rec.material)
    hay_descr    = tokenize(rec.description or "")

    score = 0
    for w in query_words:
        if w in hay_material:
            score += 2
        elif w in hay_descr:
            score += 1
        else:
            # мягкое совпадение с любым словом карточки
            if any(similar(w, hm) >= 0.8 for hm in hay_material) or \
               any(similar(w, hd) >= 0.85 for hd in hay_descr):
                score += 1
    return score


# --- основной обработчик чата -----------------------------------------------

'''
@csrf_exempt
def ask(request):
    if request.method == "POST":
        data = json.loads(request.body)
        query = data.get("query", "").lower()

        try:
            # --- 1. ORM пошук
            recs = Recommendation.objects.filter(material__icontains=query)
            if recs.exists():
                recommendations = [
                    {
                        "material": r.material,
                        "tool": r.tool,
                        "description": r.description,
                        "subcategory_id": r.subcategory.id if r.subcategory else None
                    }
                    for r in recs
                ]
                return JsonResponse({
                    "answer": f"Привіт! Для '{query}' я підібрав такі варіанти:",
                    "recommendations": recommendations
                })

            # --- 2. AI пошук
            all_data = list(Recommendation.objects.values("material", "tool", "description", "subcategory_id"))

            prompt = f"""
            Ти — AI-асистент інтернет-магазину абразивних інструментів. 
            Користувач питає: "{query}".

            У базі є такі записи: {all_data}.

            Твоє завдання:
            1) Дай коротку дружню відповідь українською (1–3 речення).
            2) Поверни JSON-об’єкт тільки з полями:
               {{
                 "material": "...",
                 "tool": "...",
                 "description": "...",
                 "subcategory_id": <число або null>
               }}

            Якщо не знайдено нічого релевантного — скажи про це у тексті, і JSON має бути з null.
            Не додавай ```json або інший Markdown, тільки чистий JSON.
            """

            response = llm.invoke(prompt)
            ai_answer = response.content.strip()

            # --- 3. Витягуємо JSON
            match = re.search(r'\{.*\}', ai_answer, re.DOTALL)
            if match:
                try:
                    rec = json.loads(match.group())
                    return JsonResponse({
                        "answer": ai_answer.split("{")[0].strip(),
                        "recommendations": [rec]
                    })
                except json.JSONDecodeError:
                    return JsonResponse({"answer": ai_answer})

            return JsonResponse({"answer": ai_answer})

        except Exception as e:
            return JsonResponse({"answer": f"⚠️ Помилка: {str(e)}"})
'''
# Регулярний вираз для пошуку ID у відповіді (наприклад, ID: 5, ID 14А, ID=3)
ID_PATTERN = re.compile(r'\b(id|ID|ід|Код)[:=\s]*(\d+|[A-Za-z0-9]+)\b', re.IGNORECASE)


@csrf_exempt
def ask(request):
    if request.method != "POST":
        return JsonResponse({"answer": "Метод не підтримується."}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"answer": "Некоректний формат запиту (JSON)."}, status=400)

    # Захист від неправильного формату
    data_dict = data[0] if isinstance(data, list) and data else data
    query = (data_dict.get("query") or "").strip()

    if not query:
        return JsonResponse({"answer": "Будь ла ласка, введіть запит."}, status=400)

    try:
        # 1. Виклик AI-агента
        response = agent_executor.invoke({"input": query})
        raw_output = response.get("output", "").strip()

        # 2. Ініціалізація результатів
        answer = raw_output
        subcategory_id_found = None

        # --- КРИТИЧНЕ ВИПРАВЛЕННЯ ---
        # Витягуємо subcategory_id з відповіді
        match = ID_PATTERN.search(raw_output)
        if match:
            # ID завжди має бути в ПЕРШІЙ групі захоплення (group(1))
            subcategory_id_found = match.group(1)

            # 3. Готуємо структуру для фронтенду
        result = {
            "answer": answer,
            "steps": [],  # Залишаємо для дебагу
        }

        # 4. Якщо знайшли ID, додаємо посилання та ПЕРЕДАЄМО ПОВНИЙ ТЕКСТ ВІДПОВІДІ
        # (який фронтенд потім розбере, бо ми не можемо витягнути tool_name тут)
        if subcategory_id_found:
            # Потрібно передати повну відповідь як "answer", а фронтенд її розбере
            # і створить картку з посиланням.
            result["subcategory_id"] = subcategory_id_found
            result["catalog_link"] = f"/products/subcategory/{subcategory_id_found}/"

        # fallback
        if not answer:
            result["answer"] = "На жаль, не вдалося знайти відповідь. Спробуйте переформулювати запит."

        # 5. Серіалізація кроків (для дебагу)
        for action, observation in response.get("intermediate_steps", []):
            result["steps"].append({
                "action": str(action),
                "observation": str(observation)
            })

        return JsonResponse(result)

    except Exception as e:
        logger.error(f"Error running AI agent for query '{query}': {e}", exc_info=True)
        return JsonResponse({
            "answer": "⚠️ Виникла внутрішня помилка при обробці запиту. Спробуйте сформулювати питання інакше.",
            "error": str(e)
        }, status=500)


# Функция для получения ID подкатегории по имени
def get_subcategory_id(name):
    return subcategory_dict.get(name, None)


# Определение материалов
whiteCorundum = 'Електрокорунд білий (25А)'
greenCarbide = 'Карбід кремнію зеленого (64С)'
grayCorundum = 'Електрокорунд нормальний (14А)'
blackCarbide = 'Карбід кремнію чорного (54С)'
ksl = 'КШЛ'

# Обновленный список данных
data = [
    {"category": "метал", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "дерево", "recommendations": [ksl]},
    {"category": "скло", "recommendations": [greenCarbide]},
    {"category": "побідит", "recommendations": [greenCarbide]},
    {"category": "твердий сплав", "recommendations": [greenCarbide]},
    {"category": "ніж", "recommendations": [whiteCorundum]},
    {"category": "латунь", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "алюміній", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "бронза", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "нікель", "recommendations": [greenCarbide]},
    {"category": "титан", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "свинець", "recommendations": [grayCorundum]},
    {"category": "нихром", "recommendations": [greenCarbide]},
    {"category": "кобальт", "recommendations": [greenCarbide]},
    {"category": "різці", "recommendations": [greenCarbide]},
    {"category": "пили","recommendations": [whiteCorundum]},
    {"category": "вали", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "заготовки", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "топори", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "фугавальні ножі", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "ножиці", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "свердла", "recommendations": [whiteCorundum]},
    {"category": "свердла з напайними пластинами", "recommendations": [greenCarbide]},
    {"category": "нержавіюча сталь", "recommendations": [greenCarbide, whiteCorundum]},
    {"category": "чавун", "recommendations": [blackCarbide]},
    {"category": "все", "recommendations": [greenCarbide]},
    {"category": "станок", "recommendations": [greenCarbide]},
    {"category": "заощадити", "recommendations": [greenCarbide]},
    {"category": "вуглецева сталь", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "інструментальна сталь", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "нержавіюча сталь", "recommendations": [greenCarbide, whiteCorundum]},
    {"category": "титановий сплав", "recommendations": [greenCarbide, whiteCorundum]},
    {"category": "високошвидкісна сталь", "recommendations": [greenCarbide, grayCorundum]},
    {"category": "литий чавун", "recommendations": [blackCarbide]},
    {"category": "молібденовий сплав", "recommendations": [greenCarbide]},
    {"category": "вольфрамовий сплав", "recommendations": [greenCarbide]},
    {"category": "марганцева сталь", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "алюмінієвий сплав", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "силумін", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "дюралюміній", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "магнієвий сплав", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "цинковий сплав", "recommendations": [whiteCorundum, grayCorundum]},
    {"category": "пластик", "recommendations": [greenCarbide]},
    {"category": "гума", "recommendations": [greenCarbide]},
    {"category": "волоконно-оптичний матеріал", "recommendations": [greenCarbide]},
    {"category": "композитний матеріал", "recommendations": [greenCarbide, whiteCorundum]},
    {"category": "граніт", "recommendations": [greenCarbide]},
    {"category": "мармур", "recommendations": [greenCarbide]},
    {"category": "фарфор", "recommendations": [greenCarbide]},
    {"category": "склокераміка", "recommendations": [greenCarbide]},
    {"category": "шкіра", "recommendations": [greenCarbide]},
    {"category": "кераміка", "recommendations": [greenCarbide]},
    {"category": "зерно", "recommendations": [grayCorundum]},
    {"category": "економія", "recommendations": [greenCarbide]},
    # Добавьте другие категории и рекомендации
]

with open('recommendation_data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)

# Синонимы для категорий и материалов
category_synonyms = {
    'залізо': 'метал',
    'свердла': 'свердло',
    'сверла': 'сверло',
    'сокира': 'топори',
    'сапка': 'сапки',
    'ніж': 'ножі',
    'все': 'все підряд',
    'економія': 'зекономити',
    'ножиці': 'ножиць',
    'алюмінієвий сплав': 'алюміній',
    'силумін': 'алюміній',
    'дюралюміній': 'алюміній',
    'магнієвий сплав': 'магній',
    'цинковий сплав': 'цинк',
    # Добавьте другие синонимы здесь
}


# Инициализация SymSpell
sym_spell = SymSpell(max_dictionary_edit_distance=2, prefix_length=7)
sym_spell.load_dictionary('frequency_dictionary_en_82_765.txt', 0, 1)

# Инициализация модели GPT
qa_pipeline = pipeline("question-answering", model="distilbert-base-uncased")

# Загрузка данных рекомендаций
with open('recommendation_data.json', 'r', encoding='utf-8') as f:
    recommendation_data = json.load(f)

# Приветственные сообщения
greetings = ['привіт', 'здрастуйте', 'добрий день', 'добрий вечір', 'добрий ранок', 'здравствуй', 'хай']

# Функция для исправления ошибок в тексте


def correct_query(query):
    suggestions = sym_spell.lookup_compound(query, max_edit_distance=2)
    if suggestions:
        return suggestions[0].term
    return query

# Функция для обработки и анализа текста


def process_query(query):
    query = query.lower()
    query = re.sub(r'[^\w\s]', '', query)  # Удаление пунктуации
    query = correct_query(query)
    words = query.split()
    return ' '.join(words)


# Обновление для сохранения состояния вопроса
pending_question = {}


@csrf_exempt
def ask_question(request):
    global pending_question
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        user_query = data.get('query', '').lower()
        response = {
            'question': '',
            'answers': [],
            'stones': []
        }

        if not user_query or any(greet in user_query for greet in greetings):
            return JsonResponse({'question': 'Здрастуйте! Який матеріал ви збираєтеся обробляти?'})

        if pending_question:
            if user_query in ['так', 'ні']:
                if user_query == 'так':
                    response['question'] = 'Рекомендую: Електрокорунд білий (25А)'
                else:
                    response['question'] = 'Рекомендую: Електрокорунд нормальний (14А)'
                pending_question = {}
                return JsonResponse(response)
            else:
                pending_question = {}

        processed_query = process_query(user_query)

        # Поиск рекомендаций в данных
        recommendations = [item['recommendations'] for item in recommendation_data if item['category'] in processed_query]

        if recommendations:
            materials = recommendations[0]
            if 'Електрокорунд білий (25А)' in materials and 'Електрокорунд нормальний (14А)' in materials:
                response['question'] = 'Чи потрібно знімати більше 3 мм робочого шару? (так/ні)'
                pending_question = {'query': processed_query}
            else:
                response['stones'] = [{'name': material, 'id': material} for material in materials]
        else:
            # Использование модели GPT для генерации ответа
            answer = qa_pipeline({
                'question': user_query,
                'context': 'Для заточки всіх видів інструментальних сталей, міді, латуні, алюмінію використовують електрокорунд білий (25А). Карбід кремнію зелений (64С) підходить для обробки твердих, крихких, в\'язких матеріалів. Електрокорунд нормальний (14А) використовується для всіх видів шліфувальних робіт, до 3мм робочого шару.'
            })['answer']
            response['question'] = answer

        return JsonResponse(response)


def assistant(request):
    context = {
        'title': 'Система порад з AI'
    }
    return render(request, "recommendation_system/assistant.html", context)


def recommend(request):
    context = {
        'title': 'Система порад'
    }
    return render(request, 'recommendation_system/index.html', context)
