from validate import *
def results():
    d=inputs()
    with zipfile.ZipFile('teacher_v4.zip') as archive:
        assert archive.testzip() is None
        info={x:json.loads(archive.read(x+'.json')) for x in ('meta','teacher','train','valid')}
    assert info['meta']['data']==digest(d)
    raw=info['teacher'];n=len(d['train'])
    assert [{k:v for k,v in r.items() if k!='teacher'} for r in raw]==d['train']+d['valid']
    assert dataset(raw[:n])==info['train'] and dataset(raw[n:])==info['valid']
    return info
if __name__=='__main__':
    from check_answers import evaluate
    info=results()
    res=evaluate(info['train']+info['valid'])
    Path('teacher_check.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
    print(len(res),sum(r['exact'] for r in res))
