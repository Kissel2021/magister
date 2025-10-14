from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import re
from symspellpy import SymSpell, Verbosity
from transformers import pipeline
from products.models import ProductSubCategory, Product


# Получение подкатегорий
subcategories = ProductSubCategory.objects.all()
subcategory_dict = {subcategory.name: subcategory.id for subcategory in subcategories}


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


def recommend(request):
    context = {
        'title': 'Система порад'
    }
    return render(request, 'recommendation_system/index.html', context)
