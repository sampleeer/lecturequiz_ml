from render import encode
from pathlib import Path
from collections import Counter
import html
names={'v4':'v4 · 1,5B + адаптер','prompt':'v4 · новая инструкция','q4':'Qwen3 4B Instruct 2507','q8':'Qwen3 8B','q8-0':'8B · понятие','q8-1':'8B · ситуация','q4-2':'4B · свойство','q8-3':'8B · изменение детали'}
def table(columns,rows):
    return '<table><thead><tr>'+''.join(f'<th>{x}</th>' for x in columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
def report(records,stats,demo,pure,version,out):
    base=stats['best']
    accepted=base['accepted']
    count=base['total']
    extra=stats['extra']
    changed=stats['extended']
    hero=''.join(f'<div><strong>{a}</strong><span>{b}</span></div>' for a,b in [
        (f'{count} / 30','страниц с вопросом после автоматического отбора из трёх попыток'),
        (f'{accepted} / {count}','выбранных вопросов приняты ИИ-редактором без изменений'),
        (f"{extra['accepted']} / 30",'страниц с пригодным вопросом за одну попытку после изменения инструкции')])
    fixed=table(['Генератор','RL · 13','Два курса · 17','Всего · 30'],[[names[key],stats['rl'][key]['accepted'],stats['other'][key]['accepted'],f"<b>{r['accepted']} / 30</b>"] for key,r in stats['fixed'].items()])
    opened=table(['Инструкция','Попытки','Формат','Автопроверка','Редактор','Обе проверки'],[[names[key] if key in names else 'Первые три вместе',r['total'],r['valid'],r['passed'],r['accepted'],r['both']] for key,r in list(stats['open'].items())+[('q8-3',extra)]])
    lect={'n1':'Николенко · 1','n3':'Николенко · 3','e1':'Ефимова · 1'}
    bd=table(['Лекция','Страницы','Выданы','Приняты из выданных','Есть пригодный'],[[lect[k],r['pages'],r['total'],r['accepted'],r['any_good']] for k,r in stats['lectures'].items()])
    first=stats['open']['q8-0']['accepted']
    result=(f"<b>Дополнительная попытка.</b> В новой инструкции просим менять ровно одну деталь в каждом неверном ответе и выбирать факт с явными условиями. ИИ-редактор принял {extra['accepted']} из 30 заданий против {first} из 30 для исходной инструкции 8B о понятиях. "
        f"Если добавить четвёртую попытку к трём исходным и заново выбрать по баллу, пригодны {changed['accepted']} из {changed['total']} выданных. Хотя бы один пригодный вариант есть на {changed['any_good']} из 30 страниц. "
        'Только 1 из 9 принятых редактором новых вопросов прошёл и автопроверку. На четырёх пригодных вопросах решающий выбирал первую позицию независимо от порядка. Мы видели ошибки на этих же страницах до изменения инструкции. Для независимого вывода нужен новый набор.')
    errors=('Среди 16 отклонённых после автоматического отбора в шести случаях нет единственного ответа, в четырёх есть неподтверждённое утверждение или ошибка в объяснении. Ещё по три случая связаны с качеством альтернатив и формулировкой. '
        'Для следующего опыта стоит отдельно проверять, можно ли отвергнуть каждую из трёх альтернатив по материалу. При недостатке данных следует сокращать тест.')
    assert stats['rejected']==dict(A=6,F=4,L=3,D=3)
    counts=Counter(r['lecture'] for r in pure)
    sample=('В учебной версии 30 заданий, включая '+str(sum(not x['id'].endswith('/edit') for x in demo))+' исходных без правок. '
        f"В отдельном наборе без правок {len(pure)} заданий, из них {counts['n1']} по первой лекции Николенко. Формулировки в нём отобраны ИИ из всех попыток и могут отличаться от автоматического выбора. Код учебного варианта <code>n1-10-42-{version}</code>.")
    alt=table(['Правило · 4 попытки на страницу','Прошли','Пригодны среди прошедших','Пригодны в выдаче'],[[n,r['passed'],r['correct'],str(r['approved'])+' / '+str(r['selected'])] for n,r in zip(['Голоса и средняя разность','Среднее логарифмов','Среднее вероятностей'],stats['sensitivity'].values())])
    doc=Path('lab-template.html').read_text()
    for k,v in dict(HERO=hero,ALT=alt,FIXED=fixed,OPEN=opened,RESULT=result,BREAKDOWN=bd,ERRORS=errors,DEMO=sample).items():doc=doc.replace('{{'+k+'}}',v)
    doc=doc.replace('/*AUDIT*/',encode(records).replace('<','\\u003c')).replace('/*LABELS*/',encode(names))
    (out/'lab.html').write_text(doc)
