'use strict';
// Same engine in the standalone HTML and in the command-line client.
function createEngine(data) {
  function check(condition, message) { if (!condition) throw Error(message); }
  function randomFor(text) {
    let n=2166136261;
    for (let i=0;i<text.length;i++) n=Math.imul(n^text.charCodeAt(i),16777619);
    return () => {
      n=(n+0x6d2b79f5)|0;
      let t=Math.imul(n^(n>>>15),1|n);
      t^=t+Math.imul(t^(t>>>7),61|t);
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  function shuffle(items,rng) {
    const a=items.slice();
    for(let i=a.length-1;i>0;i--){
      const j=Math.floor(rng()*(i+1));
      [a[i],a[j]]=[a[j],a[i]];
    }
    return a;
  }
  function parse(text){
    const s=text.toLowerCase().replace(/ё/g,'е').trim();
    const code=s.match(/^([ne]\d+)-(\d+)-(\d+)-([a-f0-9]+)$/);
    if(code){
      check(code[4]===data.version,'Код другой версии. Откройте исходный файл тренажёра.');
      return {lecture:code[1],count:+code[2],seed:+code[3]};
    }
    const cv=/ефимов|\bcv\b|компьютерн\S* зрени/.test(s);
    const nn=/николенко|нейросет/.test(s);
    check(!(cv&&nn),'Укажите только один курс.');
    let rest=s;
    function consume(pattern, fallback){
      const found=[...rest.matchAll(pattern)];
      check(found.length<=1,'Укажите одно значение для каждого параметра.');
      if(!found.length)return fallback;
      rest=rest.replace(found[0][0],' ');
      return Number(found[0][1]??found[0][2]);
    }
    const seed=consume(/(?:вариант[а-я]*|seed)\s*[:=№#]?\s*(\d+)/g,42);
    check(!/-\s*\d/.test(rest),'Нужны положительные номера и количество.');
    const count=consume(/(\d+)\s*(?:вопрос[а-я]*|задани[а-я]*|задач[а-я]*)/g,5);
    const ord=['перв','втор','треть','четверт','пят','шест','седьм'];
    rest=rest.replace(/(перв|втор|треть|четверт|пят|шест|седьм)[а-я]*\s+лекци[а-я]*/g,(_,w)=>(ord.indexOf(w)+1)+' лекция');
    const n=consume(/(?:лекци[а-я]*\s*№?\s*(\d+)|(\d+)\s*-?\s*(?:ю|ую|й|я|ой|го|е|ая|ей)?\s*лекци[а-я]*)/g,NaN);
    check(Number.isInteger(n)&&!/[0-9]|перв|втор|треть|четверт|пят|шест|седьм|лекци/.test(rest),'Напишите, например, «Николенко, лекция 1, 10 вопросов, вариант 42».');
    return {lecture:(cv?'e':'n')+n,count,seed};
  }
  function generate({lecture,count,seed}){
    const meta=data.lectures[lecture];
    check(meta && Object.hasOwn(data.lectures,lecture),'Для этой лекции нет заданий в текущем наборе. Выберите лекцию из списка.');
    const cards=data.cards.filter(c=>c.lecture===lecture);
    check(Number.isInteger(count)&&count>0&&count<=cards.length,`В этой лекции доступно от 1 до ${cards.length} вопросов. Измените количество.`);
    check(Number.isSafeInteger(seed)&&seed>=0&&seed<=999999999,'Вариант — целое число от 0 до 999999999.');
    const stream=label=>randomFor(lecture+':'+seed+':'+label);
    const groups=new Map();
    for (const card of shuffle(cards,stream('cards'))){
      if(!groups.has(card.topic))groups.set(card.topic,[]);
      groups.get(card.topic).push(card);
    }
    // One card per topic before returning to any topic.
    const queue=[];
    while(queue.length<cards.length){
      for(const group of shuffle([...groups.values()],stream('round'+queue.length))){
        if(group.length)queue.push(group.pop());
      }
    }
    const slots=shuffle(Array.from({length:count},(_,i)=>i%4),stream('slots'));
    const rotation=Math.floor(stream('offset')()*4);
    const items=queue.slice(0,count).map((c,i)=>{
      const rng=stream(c.id);
      const v=c.variants[Math.floor(rng()*c.variants.length)];
      const {q:question,answers,why}=v;
      const correct=(slots[i]+rotation)%4;
      const options=shuffle(answers.slice(1),rng);
      options.splice(correct,0,answers[0]);
      check(new Set(options).size===4,'Дубли в '+c.id);
      return {id:c.id,topic:c.topic,page:c.page,quote:c.quote,origin:c.origin,question,options,correct,why,
        feedback:options.map(a=>v.feedback[answers.indexOf(a)]),evidence:v.evidence};
    });
    return {code:[lecture,count,seed,data.version].join('-'),lecture,count,seed,...meta,items};
  }
  return {parse,generate};
}
if(typeof module!=='undefined') module.exports=createEngine;
