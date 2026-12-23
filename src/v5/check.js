'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const run=require('./engine.js');
for(const file of ['lab.html','review.html','index.html','direct.html','archive.html']){
  const content=fs.readFileSync(file,'utf8');
  new vm.Script(content.split('<script>')[1].split('</script>')[0]);
  assert(!content.includes('{{'));
  for(const [,url] of content.matchAll(/href="([^"#]+)"/g))assert(fs.existsSync(url),url);
}
let n=0,total=0;
for(const file of ['index.html','direct.html','archive.html']){
 const content=fs.readFileSync(file,'utf8');
 const data=JSON.parse(content.split('const data=')[1].split(';\nconst slides')[0]);
 const {generate,parse}=run(data);
 if(file==='index.html'){
  assert.deepEqual(require('./bank.json'),data);
  const a=generate(parse('Сделай 10 вопросов на 1ю лекцию'));
  for(const q of ['10 вопросов по первой лекции','1-ая лекция 10 вопросов','Николенко лекция №1, 10 вопросов','по 1-й лекции 10 вопросов','лекция 1 10 вопросов вариант 42',a.code])assert.deepEqual(generate(parse(q)),a);
  for(const q of ['Ефимова Николенко лекция 1','Николенко лекция 2','лекция 1 100 вопросов','лекция 0','лекция 1 вариант -8','по первой и второй лекциям','лекция 1 и 2','n1-5-42-stale','CV лекция 8','лекция 1 0 заданий','лекция 1 10 вопросов 3 вопроса'])assert.throws(()=>generate(parse(q)),q);
 }
 for(const s of ['ex1','ex2'])generate(parse(content.split('id="'+s+'">')[1].split('<')[0]));
 for(const lecture of Object.keys(data.lectures)){
   const pool=data.cards.filter(c=>c.lecture===lecture);
   for(let seed=0;seed<100;seed++)for(let count=1;count<=pool.length;count++){
     const a=generate({lecture,count,seed});assert.deepEqual(generate(parse(a.code)),a);
     const items=a.items;
     assert.equal(items.length,count);assert.equal(new Set(items.map(x=>x.question)).size,count);
     assert.equal(new Set(items.map(x=>x.id)).size,count);
     assert.equal(new Set(items.map(x=>x.topic)).size,Math.min(count,new Set(pool.map(x=>x.topic)).size));
     const slots=[0,0,0,0];
     for(const x of items){
       const c=pool.find(c=>c.id===x.id);slots[x.correct]++;
       assert(x.page>=1&&x.page<=a.pages&&x.quote&&x.why&&x.question.endsWith('?'));
       assert.equal(new Set(x.options.map(t=>t.toLowerCase().trim())).size,4);
       if(!c.calc)assert.equal(c.answers[0],x.options[x.correct]);
       total++;
     }
     assert(Math.max(...slots)-Math.min(...slots)<=1);n++;
   }
 }
}
console.log(n,'variants verified,',total,'questions');
