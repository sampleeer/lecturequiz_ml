'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const data=require('./bank.json'),{generate,parse}=require('./engine.js')(data);
for(const p of ['index.html','review.html']){
 const content=fs.readFileSync(p,'utf8');
 new vm.Script(content.split('<script>')[1].split('</script>')[0]);
 if(p==='index.html')assert.deepEqual(JSON.parse(content.split('const data=')[1].split(';\nconst slides')[0]),data);
}
const ref=generate(parse('Николенко, лекция 1, 10 вопросов, вариант 42'));
for(const q of ['10 вопросов на 1ю лекцию','по первой лекции 10 вопросов','Николенко лекция №1 10 вопросов',ref.code])assert.deepEqual(generate(parse(q)),ref);
for(const q of ['лекция 10','лекция 1 200 вопросов','лекция 2','лекция 1 вариант -8','по первой и второй лекциям','n1-5-42-abcde'])assert.throws(()=>generate(parse(q)),q);
let tests=0,n=0;
for(const lecture of Object.keys(data.lectures)){
 const cards=data.cards.filter(c=>c.lecture===lecture);
 for(let seed=0;seed<100;seed++)for(let count=1;count<=cards.length;count++){
   const a=generate({lecture,count,seed});assert.deepEqual(generate(parse(a.code)),a);
   assert.equal(new Set(a.items.map(i=>i.page)).size,count);
   const slots=[0,0,0,0];
   for(const i of a.items){
     const c=cards.find(x=>x.id===i.id);
     const v=c.variants.find(x=>x.q===i.question&&x.answers[0]===i.options[i.correct]&&i.options.every(o=>x.answers.includes(o)));
     assert(v&&v.why===i.why&&c.quote===i.quote);
     assert.equal(new Set(i.options).size,4);
     for(const [j,o] of i.options.entries())assert.equal(i.feedback[j],v.feedback[v.answers.indexOf(o)]);
     slots[i.correct]++;n++;
   }
   assert(Math.max(...slots)-Math.min(...slots)<=1);tests++;
 }
}
console.log(tests,'tests',n,'items');
