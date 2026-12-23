'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const data=require('./demo/bank.json'), api=require('./demo/engine.js')(data);
const {generate,parse}=api;
for(const q of ['Сделай тест на 1ю лекцию','по первой лекции','1-ая лекция','Николенко лекция №1','по 1-й лекции','лекция 1 вариант 42']){
  assert.deepEqual(parse(q),{lecture:'n1',count:5,seed:42});
}
assert.deepEqual(parse('Ефимова, 10 вопросов по первой лекции, вариант 7'),{lecture:'e1',count:10,seed:7});
for(const q of ['Николенко Ефимова лекция 1','лекция 5','лекция 1 1000 вопросов','лекция 0','лекция 2, вариант -8','по первой и второй лекциям','лекция 1 и 2','n1-5-42-stale','CV лекция 8','лекция 1 0 заданий','лекция 1 10 вопросов 3 вопроса']){
  assert.throws(()=>generate(parse(q)),q);
}
for(const file of ['demo/index.html','review.html','lab.html']){
 const script=fs.readFileSync(file,'utf8').split('<script>')[1].split('</script>')[0];
 new (require('node:vm').Script)(script);
}
const distinct=new Map();
const stats={version:data.version,tests:0,items:0,calculations:0};
for(const lecture of Object.keys(data.lectures)){
  const pool=data.cards.filter(c=>c.lecture===lecture);
  for(let seed=0;seed<100;seed++)for(let count=1;count<=pool.length;count++){
    const run=generate({lecture,count,seed});
    assert.deepEqual(generate(parse(run.code)),run);
    const items=run.items;
    assert.equal(items.length,count);
    assert.equal(new Set(items.map(i=>i.question)).size,count);
    assert.equal(new Set(items.map(i=>i.id)).size,count);
    assert.equal(new Set(items.map(i=>i.topic)).size,Math.min(count,new Set(pool.map(i=>i.topic)).size));
    const hits=[0,0,0,0];
    for(const i of items){
      hits[i.correct]++;
      const c=pool.find(c=>c.id===i.id);
      assert.ok(c&&i.page>=1&&i.page<=run.pages);
      assert.equal(i.quote,c.quote);distinct.set(i.question,i);
      assert.ok(i.question.endsWith('?')&&i.why.length>20,i.id);
      assert.equal(new Set(i.options.map(x=>x.toLowerCase().trim())).size,4);
      const answer=i.options[i.correct];
      if(c.calc){
        stats.calculations++;
        const nums=[...i.question.matchAll(/[−-]?\d+(?:,\d+)?/g)].map(m=>Number(m[0].replace('−','-').replace(',','.')));
        const [x,y,z,w]=nums;
        const expected={
          bert:x*y*z/10000,budget:y/z,conv:Math.floor((x-y)/2)+1,leaky:x*y,branches:x+y,sgd:x-y*z,moment:x*y,pixel:y*2,point:z*w,
          iou:Math.round(100*y/(x*2-y))/100,dense:x+y*(z-1),ffn:x*y+y*z,grpo:0,
          fps:x*y,epe:Math.hypot(x,y),patch:x*y/z/w,alpha:z*x+(1-z)*y
        }[c.calc];
        assert.ok(Math.abs(Number(answer.replace(',','.'))-expected)<1e-8,JSON.stringify(i));
      }else assert.equal(c.answers[0],answer);
      stats.items++;
    }
    assert.ok(Math.max(...hits)-Math.min(...hits)<=1);
    stats.tests++;
  }
}
for(const k of ['n1','e1']){
 const run=generate({lecture:k,count:10,seed:42});
 assert.equal(fs.readFileSync('demo/'+k+'-10-42.json','utf8'),JSON.stringify(run,null,2)+'\n');
}
console.log(stats,distinct.size);fs.writeFileSync('variants.json',JSON.stringify([...distinct.values()],null,2))
