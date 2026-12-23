const armName={direct:'Прямой запрос',routing:'Только маршрутизация',split:'Вопрос и дистракторы отдельно',last:'Последняя попытка на каждой странице',checked:'Допуск до исправлений',repaired:'Допуск после исправлений',guarded:'После дополнительных проверок'};
const verdict={A:'верно',B:'неверно',C:'мало данных'};
const route={rule:'правило курса',text:'генерация Qwen3',no_text:'нет текста'};
const rows=Object.values(data.results),audit=data.audit;
function research(){
 tab='lab';setNav();
 const a=data.metrics;
 let summary='<h1>Проверка генерации по слайдам</h1><p>Проверено страниц — '+rows.length+'. По правилам курса — '+a.routes.rule+', через Qwen3 — '+a.routes.text+', без текстового слоя — '+a.routes.no_text+'.</p>';
 if(audit.ready){
 summary+='<div style="overflow:auto"><table><thead><tr><th>Этап</th><th>Заданий</th><th>Ключ обоснован</th><th>Один ответ</th><th>Без правок</th></tr></thead><tbody>'+
 Object.entries(armName).map(([k,label])=>'<tr'+(k==='guarded'?' class="good"':'')+'><td>'+label+'</td><td>'+audit.ready[k].available+'</td>'+['key','unique','ready'].map(c=>'<td>'+audit[c][k].ready+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><p class="muted">Первый числовой столбец показывает покрытие. Следующие три — предварительная оценка ИИ-ассистента. Сначала показаны все черновики нужного формата, в последних трёх строках только допущенные к рецензированию.</p>';
 }else summary+='<p>Прямой запрос дал '+a.direct.format+' заданий нужного формата, раздельная генерация с правилами — '+a.split.format+'.</p>';
 summary+='<p>На исправление отправлено '+a.retry.n+' заданий, повторный допуск получили '+a.retry.passed+'. В пробный тест попало '+data.quizzes[0].length+'.</p><h2>Разбор по страницам</h2><div class="row"><select id="slide" aria-label="Страница">'+rows.map(r=>'<option value="'+esc(r.slide.id)+'">'+esc(r.slide.id+' · '+r.slide.topic)+'</option>').join('')+'</select><button id="step">Следующая</button></div><div id="cases"></div>';
 root.innerHTML=summary;
 const input=$('slide');
 input.onchange=cases;input.value=selectedPage||(data.results['e1-129']?'e1-129':rows[0].slide.id);
 $('step').onclick=()=>{input.selectedIndex=(input.selectedIndex+1)%rows.length;cases()};
 cases()
}
function renderRun(r,label){
 let html='<section><div class="row spread"><strong>'+label+'</strong><small>'+(r.status!=='ok'?'Ошибка формата':r.route==='rule'?(r.passed?'Ключ проверен правилом':'Ошибка пересчёта'):r.passed?'Пройдено до доп. проверок':'На проверку')+'</small></div>';
 const x=r.proposal;
 if(r.status!=='ok')return html+'<p>Статус — '+esc(r.status)+'</p><pre>'+esc(JSON.stringify(x,null,2))+'</pre></section>';
 html+='<h3>'+esc(x.q)+'</h3><table><tr><th>Вариант</th><th>Роль</th><th>Qwen2.5</th></tr>'+
 [x.answer,...x.wrong].map((v,i)=>'<tr><td>'+esc(v)+'</td><td>'+(i?'дистрактор':'ключ')+'</td><td>'+verdict[r.votes[v]]+'</td></tr>').join('')+'</table>';
 html+='<p>Ключ выбран в двух порядках — '+(r.stable_key?'да':'нет')+'.</p>';
 if(r.warnings.length)html+='<blockquote class="bad">'+r.warnings.map(esc).join(' ')+'</blockquote>';
 if(r.note)html+='<p><b>Разбор ИИ</b> · '+esc(r.note.reason)+'</p>';
 html+='<details><summary>Пояснение, выбор решателя и замечания</summary><p>'+esc(x.why)+'</p><p>Ответы решателя — '+r.answers.map(v=>esc(v??'нет ответа')).join(' / ')+'</p>';
 if(r.evidence)html+='<blockquote>'+esc(r.evidence)+'</blockquote>';
 if(r.errors.length)html+='<ul>'+r.errors.map(e=>'<li>'+esc(e)+'</li>').join('')+'</ul>';
 return html+'</details></section>'
}
function cases(){
 selectedPage=$('slide').value;
 const record=data.results[selectedPage];
 $('cases').innerHTML='<p><b>Маршрут</b> · '+route[record.route]+' · '+(record.safe_candidate?'в пробном тесте':'требуется разбор')+'</p><blockquote>'+esc(record.slide.quote||'Нет извлечённого текста.')+'</blockquote>'+
 renderRun(record.baseline,'Прямой запрос')+record.attempts.map((r,j)=>renderRun(r,j?'После исправления':r.route==='rule'?'Генератор по правилу':'Первая попытка')).join('')
}
if(!teacher)research();
