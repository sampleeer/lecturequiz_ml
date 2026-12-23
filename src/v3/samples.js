const data=require('./bank.json'), api=require('./engine.js')(data);
const out=[];
for(const lecture of Object.keys(data.lectures)){
 const count=data.cards.filter(c=>c.lecture===lecture).length;
 const split=['n4','e5'].includes(lecture)?'test':['e4','n3'].includes(lecture)?'valid':'train';
 const examples=new Map();
 for(let seed=42;seed<142;seed++){
  const run=api.generate({lecture,count,seed});
  for(const item of run.items){
   if(!examples.has(item.id))examples.set(item.id,new Set());
   const set=examples.get(item.id);
   if(set.size>=(item.origin==='Расчёт'&&split==='train'?4:1)||set.has(item.question))continue;
   set.add(item.question);out.push({lecture,split,seed,...item});
  }
 }
}
console.log(JSON.stringify(out))
