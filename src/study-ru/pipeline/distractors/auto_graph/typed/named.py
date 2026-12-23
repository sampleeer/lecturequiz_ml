"""Alternative encoding of relations. Return names in groups, no positional alignment."""
from typed_graph import *
GROUPS={'альтернативы':'A','синонимы':'S','разновидности':'V','части':'C','общие':'G','системы':'H'}
def group_prompt(x,ts):
    return f"""Ты редактор учебника по машинному обучению.
Вопрос: {x['q']}
Ключ: {x['answer']}
Сгруппируй кандидатов по отношению к ключу. Альтернативы — другие существующие понятия того же узкого типа для той же задачи, неверные в данном вопросе. Например, если ключ — алгоритм кластеризации, подойдут другие алгоритмы кластеризации. Исключи модели иной задачи, неизвестные термины и выдуманные названия. Части — компоненты ключа, системы — то, что включает ключ. Общие — родовые классы ключа. Оставь группы пустыми, если примеров нет. Копируй точные имена из списка, один термин максимум в одной группе.
Кандидаты: {json.dumps(ts,ensure_ascii=False)}
Только JSON без пояснений: """+json.dumps({k:[] for k in GROUPS},ensure_ascii=False)
def prompts(data,pools):
    return {i:group_prompt(x,sorted(unique(pool(pools[i])),key=norm)) for i,x in data.items()}
def ask(llm,tasks):
    out={}
    for pos in range(0,len(tasks),3):
        part={i:tasks[i] for i in list(tasks)[pos:pos+3]}
        out.update(llm.run('by-name-v1',part,limit=180))
    return out
def unpack(raw,ts):
    allowed={norm(t) for t in ts}
    votes={k:[] for k in allowed}
    bad=[]
    try:
        g=json.loads(raw.strip().removeprefix('```json').strip().strip('`'))
        if not isinstance(g,dict) or 'альтернативы' not in g:raise ValueError
        for group,code in GROUPS.items():
            terms=g.get(group,[])
            if not isinstance(terms,list) or any(not isinstance(t,str) for t in terms):raise ValueError
            for t in terms:
                k=norm(t)
                if k not in allowed:bad.append(t)
                elif code not in votes[k]:votes[k].append(code)
    except ValueError:return {k:'?' for k in votes},['JSON']
    return {k:(v[0] if len(v)==1 else 'U' if not v else '?') for k,v in votes.items()},bad
def main():
    llm=Engine(OUT,ROOT/'v5/weights',ROOT/'model','--replay' in sys.argv)
    data=dataset();pools=read(R/'pools.json')
    raw=ask(llm,prompts(data,pools))
    write(OUT/'named.json',raw)
if __name__=='__main__':main()
