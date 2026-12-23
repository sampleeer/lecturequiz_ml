const {chromium}=require('playwright'),path=require('path'), {pathToFileURL}=require('url');
(async()=>{
let b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--disable-sync']})
try{
const page=await b.newPage({offline:true});
const file=path.resolve(__dirname,'LectureQuiz-report-ru')
await page.goto(pathToFileURL(file+'.html').href);
await page.emulateMedia({media:'print'});
await page.evaluate(()=>document.fonts.ready)
const stats=await page.evaluate(()=>Array.from(document.querySelectorAll('section'),s=>{
const end=s.querySelector('footer').getBoundingClientRect().bottom
return [s.id,Math.round(s.getBoundingClientRect().bottom-end-49),Math.max(...Array.from(s.querySelectorAll('*'),c=>c.scrollWidth-c.clientWidth)),s.querySelector('h1').innerText.slice(0,12)]
}))
console.log(stats.map(s=>s.slice(0,3).join(' ')).join('\n'))
console.log(await page.evaluate(()=>({bad:[...document.links].filter(a=>a.hash&&a.protocol=='file:'&&!document.querySelector(a.hash)).map(x=>x.innerText),links:document.links.length})))
await page.pdf({path:file+'.pdf',printBackground:true,preferCSSPageSize:true,outline:true,tagged:true});
await page.emulateMedia({media:'screen'});await page.locator('#mode').click()
if(!await page.locator('article').first().evaluate(s=>s.isContentEditable))throw Error('editing unavailable')
const saved=page.waitForEvent('download');await page.getByText('Сохранить HTML',{exact:true}).click();console.log((await saved).suggestedFilename())
}finally{await b.close()}
})().catch(err=>{console.error(err);process.exit(1)})
