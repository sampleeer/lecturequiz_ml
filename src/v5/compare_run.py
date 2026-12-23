"""Verify an independently rerun Colab ZIP without replacing the original experiment."""
from audit import *
def compare(archive):
    def take(name):
        with zipfile.ZipFile(name) as z:
            assert z.testzip() is None
            return [json.loads(z.read(n)) for n in ('generation5.json','q4.json','votes.json','meta.json')]
    a=take('lecture_v5_compare.zip');b=take(archive)
    for x,y in zip(a[:2],b[:2]):
        assert all(x[k]==y[k] for k in ('model','revision','fingerprint'))
        assert set(x['raw'])==set(y['raw'])
        different=[k for k in x['raw'] if x['raw'][k]!=y['raw'][k]]
        print(x['model'],len(x['raw'])-len(different),'из',len(x['raw']),'совпали дословно')
        if different:print('Отличаются',*different)
    assert a[3]['revision']==b[3]['revision']
    common=[k for k in a[2] if k in b[2] and a[2][k]['fingerprint']==b[2][k]['fingerprint']]
    print('Одинаковые решения во всех четырёх порядках',sum(a[2][k]['votes']==b[2][k]['votes'] for k in common),'из',len(common),'совпадающих входов')
    print('Оригинал',a[3]['device'],'Повтор',b[3]['device'])
if __name__=='__main__':compare(sys.argv[1])
