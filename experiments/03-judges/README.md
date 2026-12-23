# 3. Сравнение моделей-судей

63 версии Qwen3 и 10 задач по правилам. F1 по однозначности составляет 0,0625 у Qwen2.5 и 0,5965 у Gemma 3. При смене судьи в очереди 19 заданий вместо 10, пригодных 9 вместо 8.

## Реализация

[experiment.py](../../src/study-ru/pipeline/judge-study/experiment.py) · [analyze.py](../../src/study-ru/pipeline/judge-study/analyze.py)

[Протокол и параметры](../../src/study-ru/pipeline/judge-study/README.md) · [Результаты](../../results/03-judges) · [Разметка и сравнение](../../src/study-ru/pipeline/judge-study/results/comparison.tsv) · [Локальная демонстрация](../../src/study-ru/pipeline/judge-study/results/index.html)

## Повтор из корня проекта

```bash
python3 scripts/reproduce.py 3
```

Команда работает с временной копией. Для повторного вывода моделей см. инструкцию модуля.
