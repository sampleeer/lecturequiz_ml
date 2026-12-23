import os,json,re,hashlib
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
bad=set('Adversarial Aesthetic Arbitrary Classifier-Free Conceptual Cycles Depthwise Disentangled Distance Driverless Dynamic Fast Foundation Gimelshein Hinton Hoback Hornik Identification Intersection Lawrence Lesson Mechanical Models Neural Output Papert Positional PrecisionRecall Process Progressive Similarity Single Soft Spatial Super The Video Wasserstein'.split())
def allowed(c):
    return c['answer'] not in bad and not re.search(r'Название|[А-Я]{5,} [А-Я]{4,}|^\d+ |[\w] \d \d |\.ru|\.com|\bвопросы к|\bDiscord\b|[A-Z][a-z]+, [A-Z][a-z]+, 19|\bзагрузить|студент|лаборатор|логин|[<>]|(?:^| )[А-Яа-я]{1,2}\d{4}',c['quote'])
a=json.load(open('ranked.json'))
train=[c for c in a if allowed(c) and c['lecture']!='e6']
val=[c for c in a if allowed(c) and c['lecture']=='e6']
for c in train+val:
    c['wrong']=[w for w in c['wrong'] if w not in bad]
    for r in a:
        if len(c['wrong'])==3:break
        if allowed(r) and r['lecture']!='e6' and c['group']==r['group'] and r['answer'].lower() not in c['quote'].lower() and r['answer'].lower() not in [w.lower() for w in c['wrong']]:
            c['wrong'].append(r['answer'])
    assert len(c['wrong'])==3
print(len(train),len(val))
Path('input.json').write_text(json.dumps(dict(train=train,valid=val),ensure_ascii=False,indent=2))
