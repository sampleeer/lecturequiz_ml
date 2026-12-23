'use strict';
// Export answer-blind material. Reviewers receive only the HTML, never the key.
const fs=require('node:fs');
const data=require('./bank.json'),engine=require('./engine.js')(data);
const results=['n1','e1'].flatMap(lecture=>{
  const count=data.cards.filter(c=>c.lecture===lecture).length;
  return engine.generate({lecture,count,seed:42}).items;
});
const blind=results.map(({id,page,question,options})=>({id,page,question,options,course:data.lectures[id.split('-')[0]].course}));
const id='review-'+data.version+'-42';
const reports=process.argv.slice(2);
if(!reports.length){
  const html=fs.readFileSync(__dirname+'/review-template.html','utf8');
  fs.writeFileSync(__dirname+'/review.html',html.replace('/*QUESTIONS*/',JSON.stringify(blind).replaceAll('<','\\u003c')).replace('/*RELEASE*/',JSON.stringify(id)));
}else{
  const reviews=reports.map(file=>JSON.parse(fs.readFileSync(file,'utf8')));
  if(new Set(reviews.map(r=>r.reviewer)).size!==reviews.length)throw Error('Повтор идентификатора рецензента');
  for(const r of reviews){
    if(r.id!==id||!r.reviewer||r.answers.length!==results.length)throw Error('Ожидался полный результат версии '+id);
    for(const [i,x] of r.answers.entries()){
      if(x.id!==results[i].id||![0,1,2,3,4,5,6].includes(x.choice))throw Error('Неверные ответы или порядок строк');
    }
  }
  const audit=results.map(({id,correct,question},i)=>{
    const answers=reviews.map(r=>r.answers[i]);
    return {id,question,correct,answers,agreement:new Set(answers.map(x=>x.choice)).size===1,
      pass:answers.every(x=>x.choice===correct&&!x.note.trim())};
  });
  const sum=f=>audit.filter(f).length;
  console.log(JSON.stringify({version:id,reviewers:reviews.length,items:audit.length,
    unanimous:reviews.length>1?sum(x=>x.agreement):null,
    accepted:sum(x=>x.pass),needsReview:audit.filter(x=>!x.pass)},null,2));
}
