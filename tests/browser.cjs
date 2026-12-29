const {chromium} = require('playwright')
const fs=require('node:fs'), assert=require('node:assert/strict')
const [address,folder,mode]=process.argv.slice(2)
const film=mode==='record'
const visit=mode==='inspect'
fs.mkdirSync(folder,{recursive:true})
const body=Buffer.from('Row 1: Cast on six stitches.\nRow 2: Knit across.')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PURL_BROWSER})
 try{
 const opts={viewport:{width:1440,height:900}}
 if(film)opts.recordVideo={dir:folder,size:opts.viewport}
 const ctx=await browser.newContext(opts)
 const p=await ctx.newPage()
 p.setDefaultTimeout(20000)
 const errors=[]
 p.on('pageerror',err=>errors.push(err.message))
 const video=p.video()
 const start=Date.now()
 async function at(sec) {
   if(film)await p.waitForTimeout(Math.max(0,sec*1000+start-Date.now()))
 }
 async function snap(name){
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'overflow '+name)
   await p.screenshot({path:folder+'/'+name+'.png',fullPage:true})
 }
 async function open(path){
   assert.equal((await p.goto(address+path,{waitUntil:'load'})).status(),200)
 }
 async function test(){
   await Promise.all([p.waitForResponse(r=>r.url().endsWith('/check')&&r.status()===200),p.click('#check')])
   await p.waitForSelector('#results:visible')
 }
 await open('/')
 if(!film){
   await p.click('#check')
   assert.match(await p.innerText('#error'),/Add a pattern/)
   await open('/')
 }
 await snap('workroom')
 await at(28)
 await p.click('#sample');await p.waitForSelector('#queue button')
 assert.equal(await p.locator('#queue button').count(),3)
 await snap('files')
 await at(45)
 await test()
 const cards=await p.innerText('#overview')
 assert.match(cards,/row 2 → 4/)
 assert.match(cards,/repeated row 3/)
 assert.match(cards,/4 rows in sequence/)
 if(!visit)assert.equal((cards.match(/New/g)||[]).length,3)
 await snap('lengths')
 await at(100)
 await p.click('button[value=words]');await snap('words')
 await at(111)
 await p.click('button[value=starts]');await snap('starts')
 await at(123)
 const [save]=await Promise.all([p.waitForEvent('download'),p.click('#save')])
 assert.equal(JSON.parse(fs.readFileSync(await save.path(),'utf8')).distinct,3)
 await at(127)
 await Promise.all([p.waitForResponse(r=>r.url().endsWith('/check')),p.click('#repeat')])
 await p.waitForFunction(()=>document.querySelector('#readout').textContent.includes('3 cached'))
 await snap('cached')
 await at(132)
 await p.click('#back');await p.click('#clear')
 for(const k of ['words','starts'])await p.uncheck('input[value='+k+']')
 await at(136)
 await p.setInputFiles('#files',['hem.txt','copy.txt'].map(name=>({name,mimeType:'text/plain',buffer:body})))
 await at(141);await test()
 assert.equal(await p.locator('#tabs button').count(),1)
 assert.match(await p.innerText('#overview'),/Duplicate/)
 await snap('pair')
 await at(154)
 await p.click('#back');await p.locator('#queue button').first().click()
 await at(157);await test()
 assert.match(await p.innerText('#overview'),/Cached/)
 await snap('renamed')
 await at(165);await p.click('a[href="/library"]')
 await p.waitForSelector('table')
 await snap('before')
 if(!visit){
   await at(177)
   await Promise.all([p.waitForEvent('load'),p.click('#transfer')])
   assert.match(await p.innerText('table'),/manual/)
 }
 await snap('library')
 if(film){
   await at(200);await ctx.close();await video.saveAs(folder+'/walk.webm')
 }else{
   await p.setViewportSize({width:390,height:844});await snap('library-small')
   await open('/');await snap('small')
   await p.click('#sample');await p.waitForSelector('#queue button');await test()
   await snap('notes-small')
 }
 assert.deepEqual(errors,[])
 console.log(film?'Recorded local end-to-end run':'PASS: 1440px and 390px, file input, duplicate, cache, warnings, readings, JSON export and SQL page')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
