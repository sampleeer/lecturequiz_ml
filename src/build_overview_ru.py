"""Rebuild the local research overview from saved metrics. Rendering needs mistune 3."""
import json,re,zipfile,html,sys
from pathlib import Path
import mistune
BASE=Path(__file__).resolve().parent
S='study-ru'
P=S+'/pipeline'
J=P+'/judge-study'
D=P+'/distractors'
A=D+'/auto_graph'
T=A+'/typed'
def read(p):return json.loads((BASE/p).read_text())
def num(v,n=1):return f'{v:.{n}f}'.replace('.',',')
def table(head,rows):
    return '\n'.join('| '+' | '.join(map(str,row))+' |' for row in [head,['---']*len(head),*rows])
def fmt(n,d):return f'{n}/{d}'
def summary():
    m=read(S+'/metrics.json')['arms'];a=read(S+'/audit-summary.json')
    p=read(P+'/run/pilot-scores.json');j=read(J+'/results/summary.json')
    d=read(D+'/run/summary.json');g=read(A+'/run/summary.json');t=read(T+'/run/summary.json')
    st=read(T+'/run/stats.json')
    assert sum(x['n'] for x in m.values())==120
    assert sum(x['passed'] for x in m.values())==91
    assert len(read(S+'/slides.json'))==30
    assert [sum(x['passed'] for x in a[k]['arms'].values()) for k in ('key','unique','ready')]==[59,30,3]
    assert [p['ready'][k]['ready'] for k in ('direct','routing','split','last','guarded')]==[1,8,9,8,8]
    assert [len(j['workflow'][k]['ready_after_guards']) for k in ('qwen','gemma')]==[8,9]
    assert [d[k]['P'] for k in ('E0','E2','E4')]==[21,28,32]
    assert [t['all'][k]['P'] for k in ('E0','A4','R4')]==[26,29,29]
    assert [st[k] for k in ('edges','valid','agree')]==[295,287,106]
    parts=[]
    def emit(s):parts.append(s.strip())
    emit(f"""# LectureQuiz · что готово и что показали эксперименты

Сводка на 23 декабря 2026 года. Русские задания с одним правильным ответом и тремя дистракторами по слайдам машинного обучения. В основных опытах использовались готовые модели без изменения весов.

[Открыть основной прототип]({P}/run/index.html) · [Пройти девять вопросов]({J}/results/preview.html) · [Первый отчёт в PDF]({S}/report.pdf) · [Проверить задания вслепую]({P}/run/review.html)

**Основной результат.** На 30 знакомых слайдах после добавления правил для формул и классификаций число заданий, пригодных без правок, выросло с 1 до 8. Все восемь подготовлены правилами. На текстовых слайдах устойчивого улучшения пока нет. Прототип полезен для подготовки черновиков с проверкой преподавателем.

**Как читать цифры.** Формат, число выданных заданий, время и ответы моделей записаны программно. Правильность по смыслу, однозначность, качество дистракторов и пригодность оценивал ИИ. Он видел методы. Независимой разметки преподавателями и данных студентов пока нет. Опыты используют пересекающиеся входы, их размеры нельзя складывать.

## 1. Что можно запустить

| Компонент | Состояние | Что делает |
|---|---|---|
| [Учебный тест]({S}/index.html) | Работает локально | 10 шаблонов, 12 сохранённых вариантов теста, объяснения и сравнение двух генераторов |
| [Генерация по PDF]({P}/README.md) | Работает на локальном Mac при наличии весов | Берёт указанные страницы, выбирает правила или текстовую модель, проверяет ответы и сохраняет версии |
| [Сравнение судей]({J}/results/index.html) | Отдельный эксперимент | Показывает оценки каждого варианта и результат замены Qwen2.5 на Gemma |
| [Подбор дистракторов]({D}/run/index.html) | Отдельный эксперимент | Сравнивает пять способов на одних вопросах и ключах |
| [Граф из лекций]({A}/run/index.html) | Отдельный модуль | Показывает соседние термины и страницы, откуда взяты названия |
| [Типы связей]({T}/run/index.html) | Отдельный модуль | Сравнивает порядок списка, группировку названий, фильтры синонимов и версий |
| [Форма оценки]({P}/run/review.html) | Готова к разметке | 73 версии. Рецензент решает вопрос до показа ключа. Есть экспорт JSON и сравнение двух рецензентов |

**Путь одного задания.** PDF с текстовым слоем → фрагмент → выбор способа генерации → вопрос, ключ и пояснение → три ошибочных варианта → программная проверка и модель-судья → не более одной попытки исправления → проверка преподавателем. Формулы пересчитываются независимо. Для известной таксономии проверяется класс. Система сохраняет исходный и исправленный варианты.

Для русского языка есть нормализация написания, часть русско-английских синонимов и сокращений, проверка повтора ключа, чисел, слишком длинного ответа, ссылок на отсутствующий контекст и нескольких конструкций согласования. Полноценная морфологическая проверка, OCR и интерпретация рисунков не реализованы. Граф и Gemma испытывались отдельно и не включаются автоматически в основную команду генерации.

## 2. Модели и промпты

30 фрагментов из трёх лекций, две модели и два промпта дали 120 генераций. A — прямой запрос. B — расширенные требования к опоре на материал, формулировке, ошибкам и согласованию с примером. Все столбцы с количествами рассчитаны из 30 попыток. Время — медиана одной генерации в этом запуске.
""")
    emit(table(['Модель и запрос','Формат','Без флагов','Опора ключа','Однозначно','Без правок','Время'],[
      [label,m[k]['passed'],m[k]['unflagged'],*[a[f]['arms'][k]['passed'] for f in ('key','unique','ready')],num(m[k]['median_sec'],2)+' с']
      for k,label in [('SA','Qwen2.5 1.5B · A'),('SB','Qwen2.5 1.5B · B'),('LA','Qwen3 4B · A'),('LB','Qwen3 4B · B')]]))
    emit(f"""Из 120 попыток 91 прошла формат, у 59 ключ имел опору, 30 заданий признаны однозначными и 3 — пригодными без правок. Расширенный запрос у Qwen3 улучшил формат с 26 до 28, но число однозначных заданий снизилось с 14 до 8. Проверки формы недостаточно.

[Исходные метрики]({S}/metrics.json) · [Оценка содержания]({S}/audit-summary.json) · [Разбор ошибок]({S}/report.html)

## 3. Архитектура генерации

Бейзлайн — один прямой запрос Qwen3-4B-Instruct-2507. В маршрутизации 10 слайдов получили программные задания, для 20 остальных сохранили прямую генерацию. В раздельной версии первый запрос создаёт вопрос и ключ с привязкой к строке, следующий — дистракторы. Таблица включает все 30 запросов в каждом условии. Снижение числа выданных заданий при фильтрации отражает отказы.""")
    labels={'direct':'Прямой запрос','routing':'Правила + прямой запрос','split':'Правила + раздельная генерация','last':'Последняя версия до фильтра','checked':'Допуск первой версии','repaired':'Допуск после повтора','guarded':'Дополнительные проверки'}
    emit(table(['Условие','Выдано','Опора ключа','Однозначно','Без правок','Из них текстовых'],[[label,p['ready'][k]['available'],*[p[f][k]['ready'] for f in ('key','unique','ready')],p['ready'][k]['ready_text']] for k,label in labels.items()]))
    emit(f"""**Что дало результат.** При маршрутизации однозначных стало 20 вместо 14. Без правок готовы 8 вместо 1. У раздельной процедуры до фильтра было 9 готовых заданий, в том числе один текстовый вопрос о Nadam. После автоматического исправления он потерялся. На 20 текстовых страницах число однозначных для прямой, раздельной и последней версий составило 10, 7 и 9, число готовых — 0, 1 и 0.

Из 19 повторных попыток 18 соблюли формат, только одна прошла полный фильтр Qwen2.5. В девяти повторах список дистракторов остался прежним. Дополнительные правила введены после просмотра ошибок. Целесообразно показывать обе версии редактору.

[Описание и примеры]({P}/RESULTS.md) · [Парные результаты]({P}/run/pilot-scores.json)

## 4. Модель-судья

Оценены 73 версии с 30 страниц. Каждая модель приняла 438 решений — проверка четырёх вариантов по отдельности и решение вопроса в двух порядках. Ниже только 63 версии Qwen3. Ещё 10 программных заданий вынесены отдельно. Положительный класс — однозначность по предварительной ИИ-разметке. Из 63 версий 30 считались однозначными и только две — полностью пригодными.""")
    judge_rows=[]
    for k,label in [('qwen','Qwen2.5 1.5B'),('gemma','Gemma 3 4B IT')]:
        z=j['generated'][k];u=z['unique']
        judge_rows.append([label,fmt(z['stable_key'],63),fmt(u['pass_count'],63),fmt(u['tp'],30),fmt(u['fp'],33),num(100*u['precision'])+'%',num(100*u['recall'])+'%',num(2*u['tp']/(2*u['tp']+u['fp']+u['fn']),4)])
    emit(table(['Судья','Ключ дважды','Допуск','Истинный допуск','Ложный допуск','Precision','Recall','F1'],judge_rows))
    emit(f"""На тех же 30 страницах с программной проверкой и дополнительными фильтрами Qwen2.5 оставила 10 кандидатов, из которых 8 пригодны без правок. Gemma оставила 19, пригодны 9. Дополнительная нагрузка составляет девять заданий на проверку ради одного пригодного. Доля готовых в очереди снизилась с 80% до 47,4%.

Девять заданий в демонстрации отобраны с учётом ИИ-разметки. Восемь созданы правилами, одно — текстовое про Nadam. Gemma проверяла готовые версии, созданные ранее с замечаниями Qwen2.5. Новый цикл исправления по замечаниям Gemma не измерен.

[Методика]({J}/RESULTS.md) · [Матрицы решений]({J}/results/summary.json)

## 5. Генерация дистракторов

Здесь зафиксированы вопросы и правильные ответы. Проверяется только выбор трёх неверных терминов. Удачная тройка требует трёх правдоподобных ошибок и четырёх различных названий вместе с ключом. Риск — число вопросов, где хотя бы один вариант допускает вторую трактовку. Это сигнал для редактора.

### Ручной словарь на 12 вопросах

Вручную заданы 62 термина в 9 категориях, русские и английские варианты написания. В E3 и E4 используется multilingual-e5-small. Отбор учитывает близость к вопросу и ключу, затем штрафует сходство с уже взятыми вариантами.""")
    names={'E0':'Сразу три варианта','E1':'Предполагаемые ошибки студента','E2':'Соседи по ручному словарю','E3':'Девять вариантов и отбор','E4':'Словарь, генерация и отбор'}
    emit(table(['Метод','Правдоподобные','Слабые','Сомнительные термины','Удачные тройки','Риск'],[[k+' · '+v,fmt(d[k]['P'],36),d[k]['W'],d[k]['U'],fmt(d[k]['full'],12),d[k]['risk']] for k,v in names.items()]))
    emit(f"""**32/36 = 88,9% только для отдельных дистракторов.** Это не доля готовых вопросов. У ручного словаря и гибрида по 8 удачных троек. По времени генерации на 12 вопросах E0 занял около 30 секунд, E4 — около 76 секунд без учёта составления словаря. E2 работает без генератора.

В дополнительном анализе E4 без кандидатов из запроса об ошибках студента сохранил 31/36 и 8 троек. Без бонуса за совпадение категории осталось 24/36 и 2 тройки. Это наблюдение получено на тех же данных после просмотра результатов.

[Разбор эксперимента]({D}/README.md) · [Сравнение по вопросам]({D}/run/index.html) · [Отключение компонентов]({D}/run/ablations.json)

### Автоматическое построение графа

В пяти лекциях обработан 551 слайд. По заголовкам, спискам, шаблонам имён и группам от Qwen3 извлечено 246 узлов терминов с учётом лекций и 160 групп. Только 83 группы содержат хотя бы два термина. Для каждого принятого названия сохранены страницы с подтверждением. Ручной словарь при извлечении не использовался.

Добавлено 8 вопросов по двум другим лекциям тех же курсов. Списки правил и тем разрабатывались на знакомом материале. Во всех сравнениях незаполненные места остаются в знаменателе.""")
    gn={'E0':'Прямая генерация','S2':'Правила извлечения','L2':'Группы Qwen','A2':'Автоматический граф','N4':'Ранжирование без графа','A4':'Гибрид с автоматическим графом'}
    emit(table(['Метод','Первые 12 · варианты','Ещё 8 · варианты','Первые 12 · тройки','Ещё 8 · тройки'],[[k+' · '+name,*[fmt(g[s][k][f],g[s][k]['n']*mult) for f,mult in [('P',3),('full',1)] for s in ('pilot','transfer')]] for k,name in gn.items()]))
    emit(f"""Автоматический гибрид уступил прямой генерации на первых 12 вопросах и превзошёл её на дополнительных 8. Для ImageReward получились StairReward, CLIPscore и PickScore. Для LSTM рядом с GRU оказались Attention и Attentive Reader. Наличие названия в лекции само по себе не подтверждает связь.

[Граф с номерами страниц]({A}/run/index.html) · [Полная таблица]({A}/run/scores.tsv)

### Типизация связей на всех 20 вопросах

Для 295 пар «ключ — кандидат» проверялись альтернативы, синонимы, подтипы, общие классы, части, целые системы и прочие связи. Две позиционные классификации совпали в 106 из 287 разобранных пар (36,9%). Ещё восемь пар нельзя было сопоставить в обоих порядках. Группировка по названиям меняла также контекст запроса. Это проверка двух процедур, а не только формата.""")
    tn={'E0':'Прямая генерация','A2':'Автоматический граф','T2':'Только согласованные соседи','A4':'Прежний гибрид','T4':'Две метки, строго','D4':'Две метки, черновик','G4':'По названиям, строго','F4':'По названиям, черновик','B4':'Отсев по согласию и правилам','R4':'Только правила написания поверх A4'}
    emit(table(['Метод','Выдано мест','Правдоподобные','Удачные тройки','Риск'],[[k+' · '+v,fmt(t['all'][k]['slots'],60),fmt(t['all'][k]['P'],60),fmt(t['all'][k]['full'],20),t['all'][k]['risk']] for k,v in tn.items()]))
    emit(f"""Правила R4 убрали backprop из альтернатив к Backpropagation. Замена Adam optimization осталась слабой. Риск уменьшился с трёх вопросов до двух при прежних 29 правдоподобных вариантах. Фильтр B4 также убрал удачный вариант GRU, поскольку модель сочла его разновидностью LSTM. Правила уточнялись на видимых примерах. Внешней проверки их эффекта пока нет.

[По каждому термину]({T}/run/index.html) · [Разметка без указания метода]({T}/run/blind.html) · [Метрики по выборкам]({T}/run/summary.json)
""")
    return parts
def append_more(parts):
    emit=lambda x:parts.append(x.strip())
    emit(f"""## 6. Остальные результаты и данные

**Поиск слайда.** Ранний корпус включает 11 лекций и 1 171 страницу. Для 77 запросов при известной лекции проверили поиск по теме с ключом до генерации и по готовому вопросу. Пересчёт по [сохранённым рангам](v3/full_search.json) показан ниже. Этот опыт проверяет извлечение страницы. Прирост качества итогового задания от подключения RAG здесь не измерен.""")
    rows=read('v3/full_search.json')['rows']
    table_rows=[]
    for k,label in [('word','TF-IDF по словам'),('char','TF-IDF по символам'),('e5','multilingual-e5-small'),('hybrid','Сумма рангов')]:
        row=[label]
        for kind in ['query','question']:
            v=[r['ranks'][k] for r in rows if r['kind']==kind]
            assert len(v)==77
            row+=[fmt(v.count(1),77),fmt(sum(n<=3 for n in v),77),num(sum(1/n for n in v)/77,3)]
        table_rows.append(row)
    emit(table(['Метод','Тема · Hit@1','Hit@3','MRR','Вопрос · Hit@1','Hit@3','MRR'],table_rows))
    emit(f"""В первом [поисковом опыте на 26 вопросах](metrics.json) TF-IDF по словам нашёл нужную страницу первой в 10 случаях, в первой тройке — в 15, MRR 0,504. На символьных триграммах результаты составили 11, 14 и 0,538.

**Раннее сравнение 4B и 8B.** При заданных ключах и альтернативах и одной инструкции редактор-ИИ принял 10/30 формулировок Qwen3 4B и 12/30 у Qwen3 8B. В режиме создания всего задания разные запросы дали 7/30, 4/30 и 9/30 для 8B и 3/30 для 4B. В последнем случае нельзя отделить эффект размера от промпта. Автоотбор из нескольких кандидатов оставил пригодный вариант на 7 страницах, хотя хотя бы один имелся на 15. [Метрики v5](v5/metrics.json). Сравнение 4B и 8B на одних и тех же 295 связях пока не проводилось.

**Учебный банк v6.** Есть задания для 26 из 30 страниц, среди них восемь численных шаблонов, 17 вручную составленных сценариев и один разбор таксономии. 438 конфигураций включают перестановки и замену чисел. Это покрытие учебного банка, а не число независимых тем или показатель качества генерации. [Метрики v6](v6/metrics.json).

**Другие пилоты.** В [отдельном прогоне по лекциям](v6-1/index.html) прямой запрос дал 16/30 результатов без заглушек, промежуточный факт с цитатой — 21/30. Ветка извлечения связей тогда не отработала из-за парсера. На [30 англоязычных контекстах SciQ](sciq-run/index.html) при генерации русских вопросов результаты без заглушек составили 8/30 и 11/30, по предварительной редакторской оценке пригодны 1 и 2. Условные индексы E1–E4 в ранних опытах обозначают другие процедуры. Ветки с обучаемыми адаптерами исключены из основного сравнения.

**Литература и датасеты.** В [обзоре от 22 декабря]({S}/report.html) есть ссылки на работы по генерации вопросов, русскоязычные модели и сервисы, примеры проблем согласования и смешанной терминологии. Приведены размеры, назначение и оговорки по лицензиям для QG-Bench RU, SberQuAD, RuBQ 2.0, MuSeRC, ruOpenBookQA, ruWorldTree, ruMMLU, XQuAD и Belebele. Также есть [заметки по исследованиям](related-work.md). Эти наборы не эквивалентны заданиям по русским слайдам ML. При проверке [валидационной части MuSeRC]({S}/muserc.json) лишь 13 из 529 вопросов имели четыре варианта с одним ключом. Для отдельного сравнения [подготовлены ноутбуки](russian/README.md) SberQuAD30 и SciQ30 на английском с парным русским переводом. Итоги новых прогонов этих ноутбуков не подтверждены.

## 7. Что означают метрики

| Метрика | Как считать и интерпретировать |
|---|---|
| Формат | Валидная структура JSON, непустые вопрос, ключ и пояснение, три неверных варианта и четыре разные строки после нормализации |
| Без флагов | В корректной структуре не сработали эвристики утечки, длины, языка, синонимов, внешних ссылок и новых чисел |
| Опора ключа | Ответ можно обосновать материалом или вычислить из условия. Для расчётов ключ перепроверяется второй реализацией |
| Однозначность | Правильный ответ один. Отсутствие варианта на слайде само по себе не доказывает его ложность |
| Пригодность без правок | Задание удовлетворяет рубрике целиком. В основном опыте знаменатель — все входы, включая отказы |
| Качество дистракторов | P — правдоподобный неверный, W — слабый, K — пересечение с ключом или риск второго ответа, U — сомнительный термин. Доля P считается от трёх мест на вопрос |
| Покрытие и риск | Сколько заданий выдано, сколько полных троек получено и в скольких вопросах есть хотя бы одна метка K |
| Precision, Recall, F1 | Доля однозначных среди допущенных, доля допущенных среди всех однозначных и их гармоническое среднее |
| Устойчивость | Совпадение выбора ключа в двух порядках либо доля совпавших типов связи. Совпадение возможно и у ошибочных ответов |
| Hit@1, Hit@3, MRR | Нужная страница первой, в тройке и среднее обратное место нужной страницы |
| Ресурсы | Время вывода, число вызовов, повторных попыток, отказов и кандидатов на проверку |

Для парных сравнений есть выигрыши, потери, разница в процентных пунктах и точный тест Мак-Немара. Например, для формата прямого запроса Qwen2.5 против Qwen3 p ≈ 0,013. Для Qwen3 при замене запроса A на B p = 0,625. Слайды связаны внутри лекций, проведено много сравнений, правила выбраны на знакомых данных. Это разведочный анализ.

## 8. Что осталось до защиты

1. **Независимая проверка.** Заморозить методы. В [протоколе]({S}/report.md) предложены 12 страниц разработки и 36 проверочных из других лекций, по девять страниц на текст, список или таблицу, формулу и рисунок. [CSV]({S}/new-set.csv) пока содержит только заголовки.
2. **Два преподавателя.** Сначала решить вопросы вслепую, затем проверить ключ, источник и варианты. Основная метрика — доля всех входов, по которым оба выбрали ключ и приняли задание без правок. Расчёт согласия, Cohen’s κ и выгрузка разногласий реализованы. Фактических значений от преподавателей нет.
3. **Практическая польза.** Измерить время редактора, число принятых заданий за час и распределение выбора дистракторов студентами. Пока правдоподобие оценивается по тексту.
4. **Упаковка для защиты.** Есть [сценарий показа]({S}/defense.md), первый отчёт и эта сводка. Финальную презентацию со всеми экспериментами ещё нужно собрать. Для демонстрации подходит сравнение одного слайда, например Nadam, и затем случай с ошибочной связью LSTM и GRU.

## 9. Код, тесты и воспроизведение

Откройте OVERVIEW-RU.html из распакованной папки. Для просмотра сохранённых результатов не нужны сеть и модели. В тестах ключи доступны в HTML. Прототип предназначен для обучения и рецензирования.

Для проверки кода в отдельной копии выполнена команда `python3 -m unittest discover` в каждом из шести каталогов. Прошли 43 теста. Это проверка программной логики. Новые генерации при составлении сводки не запускались.

| Каталог относительно study-ru | Тестов | Что читать |
|---|---|---|
| . | 6 | [Опыты с промптами]({S}/README.md) |
| pipeline | 9 | [Основная программа]({P}/README.md) |
| pipeline/judge-study | 4 | [Смена судьи]({J}/README.md) |
| pipeline/distractors | 6 | [Дистракторы]({D}/README.md) |
| pipeline/distractors/auto_graph | 9 | [Автоматический граф]({A}/README.md) |
| pipeline/distractors/auto_graph/typed | 9 | [Проверка типов]({T}/README.md) |

Команды для Python 3.10+ из корня комплекта. Для пересборки используйте копию папки. Команды обновляют сохранённые результаты в своей директории.

```bash
cd study-ru/pipeline
python3 pipeline.py --out run --baseline baseline.jsonl --replay --audit
cd distractors/auto_graph/typed
python3 replay.py
```

Для генерации по новому PDF нужны текстовый слой, pdftotext и локальное окружение MLX с весами. Инструкции находятся в [README основной программы]({P}/README.md). В комплект включены код актуальных модулей, фрагменты слайдов и журналы. Полные лекции, веса и среды Python в него не входят. Прежде чем распространять материалы курса, проверьте права на их передачу.
""")
    return '\n\n'.join(parts)+'\n'
def render(text):
    md=mistune.create_markdown(plugins=['table'])
    body=md(text)
    assert body.count('<table>')==10,body.count('<table>')
    section_names=['Прототип','Генераторы','Архитектура','Судьи','Дистракторы','Другие опыты','Метрики','До защиты','Запуск']
    sections=body.split('<h2>')
    assert len(sections)==10
    nav=''.join(f'<a href="#s{i}"><small>0{i}</small> {v}</a>' for i,v in enumerate(section_names,1))
    header=sections[0].replace('LectureQuiz · что готово и что показали эксперименты','Что готово и что показали эксперименты')
    content=''.join(f'<section id="s{i}"><h2>{s}</section>' for i,s in enumerate(sections[1:],1))
    content=content.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
    return """<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LectureQuiz · Итоги исследования</title>
<style>
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:18px}body{margin:0;color:#182f39;background:#f4f6f7;font:16px/1.57 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}a{color:#08685f;text-decoration-thickness:1px;text-underline-offset:3px}a:hover{color:#b24b14}
.top{background:#102e3a;color:#fff}.row{display:flex;align-items:center;justify-content:space-between;max-width:1220px;margin:auto;padding:17px 26px}.brand{font-weight:770;font-size:21px;letter-spacing:-.7px}.brand i{font-style:normal;color:#81dec9}.top small{color:#c6d9df;letter-spacing:1.6px}
main{max-width:1220px;display:grid;grid-template-columns:198px minmax(0,1fr);gap:24px;padding:24px;margin:auto}nav{position:sticky;top:15px;align-self:start;padding:14px 0}nav a{display:block;color:#284e5b;font-weight:600;text-decoration:none;padding:7px 10px;border-radius:6px;font-size:14px}nav a.active,nav a:hover{background:#dceee9;color:#09584d}nav small{display:inline-block;width:25px;font-size:11px;font-variant-numeric:tabular-nums;color:#5a7a83}nav button{margin:20px 10px}button{border:1px solid #cad6db;background:white;border-radius:6px;font:inherit;font-size:14px;color:#245465;padding:8px 10px;cursor:pointer}
header,section{background:white;border:1px solid #dfe7ea;border-radius:13px;padding:clamp(16px,3vw,34px);margin-bottom:20px;overflow-wrap:anywhere}h1,h2,h3{line-height:1.2;color:#123442;letter-spacing:-.035em;margin:0 0 16px}h1{font-size:clamp(28px,3.8vw,42px);max-width:710px}h2{font-size:27px}h3{font-size:21px;margin-top:30px}p{margin:14px 0}p:last-child{margin-bottom:0}header p:nth-of-type(3){padding:15px 20px;background:#ecf7f3;border-left:4px solid #20836e;border-radius:3px}header p:last-child{font-size:14px;color:#465e69}
.scroll{overflow:auto;border:1px solid #dae4e7;border-radius:8px;margin:17px 0}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.42;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:10px 12px;vertical-align:top;word-break:normal;overflow-wrap:normal}th{background:#e8eff2;color:#24495a}td{border-top:1px solid #e3eaec}td:first-child{font-weight:550;min-width:132px}tr:nth-child(even){background:#f8fafb}tr:hover td{background:#e8f6f1}li{margin:9px 0}code{font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere;color:white;background:#143846;padding:15px 20px;border-radius:8px}
#s1 table,#s7 table{min-width:500px}#s9 table{min-width:490px}footer{font-size:13px;color:#546d78;padding:0 0 40px}
@media(max-width:850px){main{grid-template-columns:minmax(0,1fr);padding:12px;gap:8px}nav{display:flex;position:static;overflow:auto;gap:7px;padding:4px 0 8px}nav a{white-space:nowrap}nav button{display:none}.row{padding:12px 18px}.top small{font-size:11px}body{font-size:15px}th,td{padding:9px 10px}h2{font-size:23px}}
@media print{body{font-size:10pt;background:white}main{display:block;padding:0}nav,.top small,footer{display:none}.top{background:white;color:#123442}.brand i{color:#08685f}section,header{padding:0;border:none;margin:0 0 25px}h1{font-size:24pt}h2{font-size:16pt}h3{font-size:13pt}h1,h2,h3{break-after:avoid}.scroll{overflow:visible;border:none}table{font-size:8pt;min-width:0!important}th,td{padding:5px 6px;overflow-wrap:anywhere}td:first-child{min-width:0}tr{break-inside:avoid}a{text-decoration:none}pre{background:white;color:black}header p:last-child{font-size:10pt}}
</style></head>
<body><div class="top"><div class="row"><div class="brand">Lecture<i>Quiz</i></div><small>ИТОГИ · ML / RU</small></div></div><main><nav>"""+nav+"""<button onclick="window.print()">Печать</button></nav><div><header>"""+header+'</header>'+content+"""<footer>LectureQuiz · Локальная сводка · 23 декабря 2026</footer></div></main><script>
const links=[...document.querySelectorAll('nav a')], sections=[...document.querySelectorAll('section')];
function track(){let pick=0;sections.forEach((s,i)=>{if(s.getBoundingClientRect().top<=150)pick=i});links.forEach((a,i)=>a.classList.toggle('active',i===pick))}
track();window.addEventListener('scroll',track,{passive:true})
</script></body></html>"""
def main():
    text=append_more(summary())
    doc=render(text)
    files=set()
    for href in re.findall(r'href="([^"]+)"',doc):
        if href.startswith('#'):continue
        f=BASE/href
        assert f.is_file() and f.stat().st_size,href
        files.add(f)
    print('Linked files',len(files))
    for ext,content in [('html',doc),('md',text)]:
        path=BASE/('OVERVIEW-RU.'+ext)
        path.write_text(content)
        files.add(path)
    files.add(Path(__file__).resolve())
    for name in ['study-ru','russian']:
        files.update(f for f in (BASE/name).rglob('*') if f.is_file() and '__pycache__' not in f.parts and not f.name.startswith('.'))
    for name in ['sciq-run/metrics.json','v6-1/README.md']:
        files.add(BASE/name)
    with zipfile.ZipFile(BASE/'LectureQuiz-overview-ru.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files):
            assert f.suffix not in ('.safetensors','.bin')
            z.write(f,'LectureQuiz/'+f.relative_to(BASE).as_posix())
    print('Packaged',len(files))
if __name__=='__main__':main()
