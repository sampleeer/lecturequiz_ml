# 2. Маршрутизация и исправление

30 входов, из них 10 распознаны правилами. При добавлении правил готовность выросла с 1 до 8 из 30. Все 8 заданий созданы правилами. Повтор потерял единственный готовый текстовый вопрос.

## Реализация

[pipeline.py](../../src/study-ru/pipeline/pipeline.py) · [rules.py](../../src/study-ru/pipeline/rules.py) · [validate.py](../../src/study-ru/pipeline/validate.py)

[Протокол и параметры](../../src/study-ru/pipeline/README.md) · [Результаты](../../results/02-routing) · [Разметка и сравнение](../../src/study-ru/pipeline/pilot-audit.tsv) · [Локальная демонстрация](../../src/study-ru/pipeline/run/index.html)

## Повтор из корня проекта

```bash
python3 scripts/reproduce.py 2
```

Команда работает с временной копией. Для повторного вывода моделей см. инструкцию модуля.
