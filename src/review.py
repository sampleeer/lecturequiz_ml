"""Interactive, offline review of model suggestions."""
from pathlib import Path
import json
from experiment import save
path=Path('approved.json')
bank=json.loads(path.read_text()) if path.exists() else []
for row in json.loads(Path('draft.json').read_text()):
    print('Страница',row['page'],row['source'])
    print(row['question'],*row['options'],sep='\n')
    if row['errors']:
        print('Автопроверка не пройдена',row['errors'])
        continue
    if input('Есть ровно один верный ответ и он подтверждён слайдом? [да/нет] ')!='да':continue
    explanation=input('Пояснение к ответу: ').strip()
    if not explanation:continue
    if any(item[2]==row['question'] for item in bank):
        print('Уже добавлено')
        continue
    bank.append([row['lecture']-1,row['page'],row['question'],row['options'],explanation,3])
    save(path,bank)
    print('Добавлено. Для обновления тренажёра запустите python3 build.py')
