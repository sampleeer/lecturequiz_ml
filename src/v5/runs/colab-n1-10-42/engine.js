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
  function calculation(name,rng){
    const pick=a=>a[Math.floor(rng()*a.length)];
    const fmt=x=>String(Math.round(x*1000)/1000).replace('.',',');
    const task=(q,opts,why)=>[q,opts.map(fmt),why];
    switch(name){
      case 'bert':{
        const n=pick([100,200,300,400,500,600,700,800,900,1000]);
        return task(`В пакете ${n} токенов. Для обучения BERT выбрали ровно 15% позиций. Из выбранных 80% заменили маркером [MASK]. Сколько маркеров добавлено?`,[n*12/100,n*15/100,n*80/100,n*3/100],`Выбрано ${n*15/100} позиций. На маркер заменяют 80% из них, то есть 12% исходного пакета. Ответ — ${n*12/100}.`);
      }
      case 'budget':{
        const n=pick([2,3,4,5]),d=pick([12,24,36,48])*n;
        return task(`По оценке C ≈ 6ND бюджет обучения не меняется. Раньше использовали ${d} млрд токенов. Число параметров умножили на ${n}. Сколько миллиардов токенов доступно теперь?`,[d/n,d,d*n,d-n],`При постоянном произведении ND число токенов уменьшается в тот же раз, в который выросла модель. ${d} / ${n} = ${d/n}.`);
      }
      case 'conv':{
        const w=pick([16,24,32,48,64]),k=pick([3,5,7]);
        return task(`Ширина входа ${w}, ядра — ${k}. Сдвиг равен двум, заполнения нет, дилатация равна единице. Какова ширина выхода свёртки без округления вверх?`,[Math.floor((w-k)/2)+1,Math.floor((w-k)/2),Math.floor((w-k)/2)+2,w-k+1],`Учитываются только полные окна. По формуле ⌊(${w} − ${k}) / 2⌋ + 1 получаем ${Math.floor((w-k)/2)+1}.`);
      }
      case 'leaky':{
        const x=pick([2,4,6,8,10]),a=pick([0.01,0.05,0.1,0.2]);
        return task(`Каков выход Leaky ReLU при входе −${x} и наклоне отрицательной ветви ${fmt(a)}?`,[-x*a,0,x*a,-x],`Для отрицательного входа берём ax. Получаем ${fmt(a)} × (−${x}) = ${fmt(-a*x)}. Ноль дала бы обычная ReLU.`);
      }
      case 'branches':{
        const x=pick([3,5,7,9]),y=pick([2,4,6,8]);
        return task(`Две ветви графа дают вклады ${x} и −${y} в производную одной потери по общему входу. Каков суммарный градиент?`,[x-y,x+y,-x*y,(x-y)/2],`По цепному правилу вклады разных путей складываются со знаками. Получаем ${x} − ${y} = ${x-y}.`);
      }
      case 'sgd':{
        const w=pick([4,5,6,7]),g=pick([-3,-2,2,3]),lr=pick([0.1,0.2,0.3]);
        return task(`Вес равен ${w}, градиент равен ${g}, шаг равен ${fmt(lr)}. Каким станет вес после одного обновления SGD без инерции и регуляризации?`,[w-lr*g,w+lr*g,w-g,-lr*g],`Из веса вычитают шаг, умноженный на градиент. ${w} − ${fmt(lr)} × (${g}) = ${fmt(w-lr*g)}.`);
      }
      case 'moment':{
        const u=pick([2,4,6,8]),r=pick([0.2,0.6,0.8,0.9]);
        return task(`В методе моментов uₜ = γuₜ₋₁ + ηgₜ. Прошлая скорость равна ${u}, γ = ${fmt(r)}, текущий градиент нулевой. Какова новая скорость?`,[r*u,u,0,u*(1-r)],`Даже без текущего градиента сохраняется часть скорости. ${fmt(r)} × ${u} = ${fmt(r*u)}.`);
      }
      case 'pixel':{
        const n=pick([8,12,16,24,32]);
        return task(`Pixel shuffle с коэффициентом 2 превращает четыре карты ${n} × ${n} в одну квадратную карту. Какова длина её стороны?`,[2*n,n,4*n,n/2],`Число элементов сохраняется. Площадь растёт в 4 раза, сторона в 2 раза, до ${2*n}.`);
      }
      case 'point':{
        const c=pick([16,32,64]),f=pick([4,8,12]);
        return task(`У обычной свёртки 1×1 без смещений ${c} входных каналов и ${f} фильтров. Сколько обучаемых весов?`,[c*f,c+f,c,f],`Каждый фильтр смешивает все входные каналы. Нужно ${c} × ${f} = ${c*f} весов.`);
      }
      case 'iou':{
        const s=pick([60,90,120,150]), overlap=pick([0.2,0.3,0.4,0.5])*s;
        const round=v=>Math.round(v*100)/100;
        const union=2*s-overlap;
        return task(`Площадь каждой из двух рамок равна ${s}, их пересечение равно ${overlap}. Каков IoU с округлением до сотых?`,[round(overlap/union),overlap/s,round(overlap/(2*s)),1-round(overlap/union)],`Площадь объединения равна ${2*s} − ${overlap} = ${union}. IoU равен ${overlap} / ${union} ≈ ${fmt(round(overlap/union))}.`);
      }
      case 'dense':{
        const c=pick([16,32,64]),k=pick([8,12]),m=pick([3,4,5]);
        return task(`На входе блока DenseNet ${c} каналов. Каждый слой добавляет ${k}. Сколько каналов получает слой № ${m}, если нумерация с единицы?`,[c+k*(m-1),c+k*m,k*(m-1),c+k*(m+1)],`Учитываются ${m-1} предыдущих слоёв вместе с исходным входом. ${c} + ${k} × ${m-1} = ${c+k*(m-1)}.`);
      }
      case 'ffn':{
        const d=pick([32,64,128]);
        return task(`В FFN две линейные проекции ${d} → ${4*d} → ${d}. Сколько в них весов без смещений?`,[8*d*d,4*d*d,2*d*d,8*d],`Каждая матрица содержит ${4*d*d} весов. Вместе это 8d² = ${8*d*d}.`);
      }
      case 'grpo':{
        const a=pick([2,4,6,8]);
        return task(`Все четыре попытки GRPO получили награду ${a}. Чему равно нормированное преимущество каждой при ε > 0?`,[0,a,1,-a],`Средняя награда тоже равна ${a}. Числитель равен нулю, а добавка ε делает знаменатель положительным.`);
      }
      case 'fps':{
        const f=pick([24,25,30,60]),s=pick([3,5,7,9]);
        return task(`Видео длится ровно ${s} с при постоянной частоте ${f} FPS. Сколько в нём кадров?`,[f*s,f*(s-1),f+s,f],`За каждую секунду показывают ${f} кадров, всего ${f} × ${s} = ${f*s}.`);
      }
      case 'epe':{
        const t=pick([1,2,3,4]);
        return task(`Ошибка вектора потока в одном пикселе равна (${3*t}, −${4*t}). Каков EPE для этого пикселя?`,[5*t,7*t,25*t*t,t],`Евклидова длина равна √(${3*t}² + ${4*t}²) = ${5*t}.`);
      }
      case 'patch':{
        const x=pick([12,14,16,20]),p=pick([8,16]);
        return task(`Кадр ${x*p} × ${x*p} делят на неперекрывающиеся патчи ${p} × ${p}. Сколько патчей получится без служебных токенов?`,[x*x,x,x*x+1,2*x],`По каждой оси помещается ${x} патчей. Всего ${x}² = ${x*x}.`);
      }
      case 'alpha':{
        const b=pick([10,20,30]),f=pick([150,190,230]),a=pick([0.25,0.75]);
        return task(`В одном канале цвет объекта F = ${f}, фона B = ${b}, α = ${fmt(a)}. Каков цвет смеси по формуле маттинга?`,[a*f+(1-a)*b,(1-a)*f+a*b,f,b],`I = αF + (1 − α)B = ${fmt(a)} × ${f} + ${fmt(1-a)} × ${b} = ${fmt(a*f+(1-a)*b)}.`);
      }
      default:throw Error('Неизвестная задача '+name);
    }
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
      const model=c.alt && rng()<0.5;
      const [question,answers,why]=c.calc?calculation(c.calc,rng):[model?c.alt:c.q,c.answers,c.why];
      const correct=(slots[i]+rotation)%4;
      const options=shuffle(answers.slice(1),rng);
      options.splice(correct,0,answers[0]);
      check(new Set(options).size===4,'Дубли в '+c.id);
      return {id:c.id,topic:c.topic,page:c.page,quote:c.quote,origin:c.calc?'Расчёт':model?'Qwen · редактура':c.origin||'Редакция',question,options,correct,why};
    });
    return {code:[lecture,count,seed,data.version].join('-'),lecture,count,seed,...meta,items};
  }
  return {parse,generate};
}
if(typeof module!=='undefined') module.exports=createEngine;
