from pathlib import Path
src=Path('quiz.html').read_text()
Path('/tmp/lecture-quiz-test.html').write_text(src.replace('</script>',"""
for(let c=0;c<2;c++){
 $('course').selectedIndex=c;courses();$('amount').value=pool.length;$('start').click();
 const size=pool.length;
 for(let i=0;i<size;i++){
  const buttons=[...document.querySelectorAll('#game section button')];
  buttons.find(b=>b.textContent!==run[index][3][0]).click();
  document.querySelector('#game section .primary').click();
 }
 if(missed.length!==size)throw Error('wrong count');
 $('retry').click();
 for(let i=0;i<size;i++){
  const buttons=[...document.querySelectorAll('#game section button')];
  buttons.find(b=>b.textContent===run[index][3][0]).click();
  document.querySelector('#game section .primary').click();
 }
 if(!$('retry').hidden||missed.length)throw Error('retry');
 $('again').click()
}
document.body.setAttribute('data-test','passed');
</script>"""))
