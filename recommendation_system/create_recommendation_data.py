import json

# Определение материалов
whiteCorundum = {"name": "Електрокорунд білий (25А)", "id": 3}
greenCarbide = {"name": "Карбід кремнію зеленого (64С)", "id": 4}
grayCorundum = {"name": "Електрокорунд нормальний (14А)", "id": 1}
blackCarbide = {"name": "Карбід кремнію чорного (54С)", "id": 1}
ksl = {"name": "КШЛ", "id": 5}

# Обновленный список данных
data = {
    "recommendations": [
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
        {"category": "пили", "recommendations": [whiteCorundum]},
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

    ],
    "synonyms": {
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

    }
}

with open('recommendation_data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)
