from rank import read
c=read('candidates.json')
for i in read('items.json'):
    print(i,' '.join(str(j)+'='+x['text'] for j,x in enumerate(c,1) if x['id']==i))
