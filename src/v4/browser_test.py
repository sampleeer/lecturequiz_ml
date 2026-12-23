"""Generate an end-to-end fixture from the real, self-contained app."""
from pathlib import Path
import json
base=Path(__file__).resolve().parent/'demo'
src=base/'slides-local.html'
if not src.exists():src=base/'index.html'
snapshots=[(base/(k+'-10-42.json')).read_text() for k in ('n1','e1')]
test="""
function expect(value){if(!value)throw Error('failed browser check')}
for(const snapshot of SNAPSHOTS){
 const ref=JSON.parse(snapshot);
 $('query').value=ref.course+', 10 вопросов по первой лекции';
 $('ask').requestSubmit();
 $('start').click();
 expect(JSON.stringify(quiz,null,2)+'\\n'===snapshot);
 for(const item of ref.items){
   expect($('game').querySelector('h2').textContent===item.question);
   const options=$('game').querySelectorAll('button.ans');
   expect(options.length===4);
   options[(item.correct+1)%4].click();
   expect(options[item.correct].classList.contains('good'));
   expect($('game').querySelector('blockquote').textContent===item.quote);
   if(Object.keys(slides).length)expect($('game').querySelector('img').src===slides[item.id]);
   $('game').querySelector('button.primary').click();
 }
 expect($('game').querySelector('h1').textContent==='0 из 10 верно');
 $('game').querySelector('button.primary').click();
 for(const item of ref.items){
   $('game').querySelectorAll('button.ans')[item.correct].click();
   $('game').querySelector('button.primary').click();
 }
 expect($('game').querySelector('h1').textContent==='10 из 10 верно');
 $('back').click();
 apply(ref.code);$('start').click();
 expect(JSON.stringify(quiz,null,2)+'\\n'===snapshot);
 $('back').click();
}
document.body.setAttribute('data-test','passed');document.title='LectureQuiz V4 TEST PASSED';
""".replace('SNAPSHOTS',json.dumps(snapshots,ensure_ascii=False))
Path('/tmp/lecture-quiz-v4-test.html').write_text(src.read_text().replace('</script>',test+'</script>'))
print('Testing',src.name)
