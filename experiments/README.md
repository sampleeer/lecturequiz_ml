# Эксперименты

В каждом каталоге есть описание и исполняемая конфигурация experiment.json. Общий запуск выполняет scripts/reproduce.py. Исходные модули расположены в src с сохранением относительных путей между ними.

1. [Модели и промпты](01-prompts) · [Код](../src/study-ru) · [Результаты](../results/01-prompts)
2. [Маршрутизация и исправление](02-routing) · [Код](../src/study-ru/pipeline) · [Результаты](../results/02-routing)
3. [Сравнение моделей-судей](03-judges) · [Код](../src/study-ru/pipeline/judge-study) · [Результаты](../results/03-judges)
4. [Дистракторы при фиксированном ключе](04-distractors) · [Код](../src/study-ru/pipeline/distractors) · [Результаты](../results/04-distractors)
5. [Граф терминов из лекций](05-graph) · [Код](../src/study-ru/pipeline/distractors/auto_graph) · [Результаты](../results/05-graph)
6. [Типы связей и фильтры](06-relations) · [Код](../src/study-ru/pipeline/distractors/auto_graph/typed) · [Результаты](../results/06-relations)
