import gc
rev8='b968826d9c46dd6066d109eabc6255188de91218'
pilot=[(r['id']+'/3',contrast(r),300) for r in data['open']]
assert len(pilot)==30
p3=Path('contrast.json')
extra=json.loads(p3.read_text()) if p3.exists() else dict(revision=rev8,fingerprint=sha([rev8,pilot]),raw={})
assert extra['fingerprint']==sha([rev8,pilot])
if 'model' in globals():del model
gc.collect();torch.cuda.empty_cache()
if len(extra['raw'])<len(pilot):
    tok,model=load_on_gpu('Qwen/Qwen3-8B',rev8)
    for start in range(0,len(pilot),10):
        group=pilot[start:start+10]
        if all(x[0] in extra['raw'] for x in group):continue
        for (uid,_,_),s in zip(group,generate(group)):extra['raw'][uid]=s.strip()
        p3.write_text(json.dumps(extra,ensure_ascii=False))
        print('Contrast',len(extra['raw']),flush=True)
    del model
    gc.collect();torch.cuda.empty_cache()
allrows=[item(r,'q8-3',extra['raw'][r['id']+'/3']) for r in data['open']]
