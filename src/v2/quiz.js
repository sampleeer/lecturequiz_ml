'use strict';
const fs=require('node:fs'),crypto=require('node:crypto');
const data=require('./bank.json');
const {version,...rest}=data;
const signature=crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/engine.js')).update(JSON.stringify(rest)).digest('hex').slice(0,12);
if(signature!==version)throw Error('Несовместимые файлы. Выполните python3 publish.py.');
const engine=require('./engine.js')(data);
try{
  const args=process.argv.slice(2);
  if(args[0]==='--list'){
    for(const [key,m] of Object.entries(data.lectures))console.log(key,m.course,m.number,m.title,data.cards.filter(c=>c.lecture===key).length);
  }else if(args[0]==='--verify'){
    const saved=fs.readFileSync(args[1],'utf8');
    const replay=engine.generate(engine.parse(JSON.parse(saved).code));
    if(JSON.stringify(replay,null,2)+'\n'!==saved)throw Error('Вариант изменён.');
    console.log('Совпадение до байта',replay.code);
  }else{
    const quiz=engine.generate(engine.parse(args.join(' ')));
    console.log(JSON.stringify(quiz,null,2));
  }
}catch(e){console.error(e.message);process.exitCode=1}
