// Run with an existing Playwright installation and Chromium.
const { chromium }=require('playwright');
const { pathToFileURL }=require('node:url');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
function checkOverviewLabels(board){
  // Small notes can fit at full size. Exercise their overview styles too.
  const wasCompact=board.classList.contains('compact');
  board.classList.add('compact');
  try{
    for(const card of board.querySelectorAll('.noteCard')){
      const label=getComputedStyle(card.querySelector('.label'));
      if(label.backgroundColor!=='rgba(0, 0, 0, 0)'||label.backgroundImage!=='none')
        throw Error('Selection-like label fill on '+card.dataset.node);
      if(label.color===getComputedStyle(card).backgroundColor)
        throw Error('Invisible label on '+card.dataset.node);
    }
  }finally{board.classList.toggle('compact',wasCompact)}
}
async function visit(browser,file,fault){
  const context=await browser.newContext({offline:true,viewport:{width:1400,height:940}});
  try{
    const p=await context.newPage(),errors=[];
    p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
    if(fault)await p.addInitScript(reason=>{
      if(reason==='memory')Object.defineProperty(navigator,'deviceMemory',{get:()=>.001});
      else{
        let n=0;
        Object.defineProperty(performance,'now',{value:()=>n++*16001});
      }
    },fault);
    await p.goto(pathToFileURL(path.resolve(file)).href);
    await p.waitForFunction(()=>document.documentElement.dataset.reader,undefined,{timeout:22000});
    const status=await p.locator('html').getAttribute('data-reader');
    assert.deepEqual(errors,[]);
    if(fault){
      assert.equal(status,'error');
      const message=await p.locator('[role=alert]').innerText();
      assert.match(message,fault==='memory'?/memory/i:/time budget/);
      assert(await p.locator('#workspace').isHidden());assert(await p.locator('a.open').isVisible());
      assert.equal(await p.locator('header :is(button,input,select):enabled').count(),0);
      assert.match(await p.locator('a.open').getAttribute('href'),/^data:application\/pdf;base64,/);
      console.log(fault,message);return;
    }
    assert.equal(status,'ready');
    const input=fs.readFileSync(file,'utf8');
    const data=JSON.parse(input.match(/const data=(.+?),runs=/)[1]);
    const counts=await p.evaluate(()=>[document.querySelectorAll('[data-node]').length,document.querySelectorAll('g[data-link]').length]);
    assert.deepEqual(counts,[Object.keys(data).length,Object.values(data).reduce((s,row)=>s+row.needs.length,0)]);
    const visible=()=>p.locator('g[data-link]:not(.quiet)').count();
    assert.equal(await visible(),0);
    const first=Object.keys(data).find(k=>data[k].refs?.length);
    const root=p.locator('[data-node="'+first+'"]');
    const initial=await p.locator('#actual').innerText();
    await root.click({modifiers:['Shift']});await p.mouse.move(1,1);
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'original');
    assert.equal(initial,await p.locator('#actual').innerText());
    assert((await visible())>0);
    await p.locator('#pin').click();const pinned=await visible();
    await p.locator('#dismiss').click();assert.equal(await visible(),pinned);
    await p.locator('#clearSelection').click();assert.equal(await visible(),pinned);
    await p.locator('#clearPins').click();assert.equal(await visible(),0);
    await p.locator('#browse').click();
    const wanted=Object.keys(data).find(k=>new Set(data[k].rects.map(r=>r[0])).size>1)||first;
    await p.locator('#hits [data-to="'+wanted+'"]').click();
    await p.locator('#magnify').click();
    assert.equal(await p.locator('#large .excerptPage').count(),data[wanted].rects.length);
    await p.locator('#zoomClose').click();
    await p.locator('#detail [data-page]').last().click();
    assert.equal(await p.locator('#pageTitle').innerText(),'Page '+data[wanted].rects.at(-1)[0]);
    await p.locator('#closePaper').click();
    await p.locator('#dismiss').click();await p.locator('#clearSelection').click();await p.locator('#fit').click();
    assert.equal(await p.locator('#moveNodes').getAttribute('aria-pressed'),'false');
    await p.locator('#moveNodes').click();
    const r=await root.boundingBox(),x=r.x+r.width/2,y=r.y+r.height/2;
    await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+76,y+54,{steps:4});await p.mouse.up();
    assert(await p.locator('#inspector').isHidden(),'Dragging a card opened a level');
    assert(await p.locator('#resetLayout').isEnabled());
    const moved=await root.boundingBox();
    assert(Math.hypot(moved.x-r.x,moved.y-r.y)>1);
    await p.locator('#moveNodes').click();
    assert.deepEqual(await root.boundingBox(),moved,'Locking nodes discarded a manual position');
    await p.locator('#resetLayout').click({timeout:18000});
    const after=await root.boundingBox();
    assert(Math.abs(after.x-r.x)<.3&&Math.abs(after.y-r.y)<.3);
    // Exercise the actual mouse controls on the standalone page.
    const actions=()=>p.locator('#moreActions').click();
    const right=async()=>{
      await root.click({button:'right'});
      assert(await p.locator('#inspector').isVisible()&&await p.locator('#quickMenu').isHidden());
    };
    const menu=id=>p.locator('#quickMenu [data-action="'+id+'"]').click();
    const choice=(group,id)=>p.locator('#'+group+' [data-value="'+id+'"]').click();
    const position=()=>p.locator('#board').evaluate(el=>el.style.transform);
    const before=await position();
    await p.mouse.move(x,y);await p.mouse.down({button:'middle'});
    await p.mouse.move(x-40,y-26,{steps:4});await p.mouse.up({button:'middle'});
    assert.notEqual(await position(),before);
    assert(await p.locator('#resetLayout').isDisabled()&&await p.locator('#inspector').isHidden());
    await p.locator('#fit').click();
    await right();
    assert.equal(await p.locator('#detail .kicker span').first().textContent(),data[first].id);
    await p.locator('#dismiss').click();
    assert(await p.locator('#inspector').isHidden());
    await actions();await menu('enlarge');
    assert(await p.locator('#zoom').isVisible());await p.locator('#zoomClose').click();
    await actions();await menu('page');
    assert.equal(await p.locator('#pageTitle').innerText(),'Page '+data[first].rects[0][0]);
    await p.locator('#closePaper').click();
    await actions();await menu('pin');
    assert(await p.locator('#pins').isVisible()&&await p.locator('#inspector').isHidden());
    await actions();await menu('pin');
    assert(await p.locator('#pins').isHidden());
    await actions();await menu('inputs');
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'inputs');
    const closure=new Set([first]);
    for(const k of closure)for(const t of data[k].needs)closure.add(t);
    assert.equal(await p.locator('[data-focus-link]:not(.quiet)').count(),
      [...closure].reduce((n,k)=>n+data[k].needs.length,0));
    assert.equal(await p.locator('[data-focus-link]:not(.secondaryLink)').count(),data[first].needs.length);
    await right();await actions();await p.keyboard.press('Escape');
    assert(await p.locator('#quickMenu').isHidden()&&await p.locator('#inspector').isVisible());
    await actions();await menu('full');
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'full');
    await root.click();
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'inputs');
    assert.equal(await p.locator('[data-level-key]').count(),1);
    await actions();await menu('original');
    const selected=await position();
    for(const mode of ['all','results','focus']){
      await choice('lineMode',mode);
      assert.equal(await position(),selected);
      assert.equal(await root.getAttribute('aria-pressed'),'true');
      if(mode==='all')assert.equal(await visible(),counts[1]);
    }
    for(const mode of ['dark','light','dim']){
      await choice('theme',mode);
      assert.equal(await p.locator('html').getAttribute('data-theme'),mode);
      await p.locator('#board').evaluate(checkOverviewLabels);
      assert.equal(await position(),selected);
    }
    await p.locator('#dismiss').click();
    await actions();await menu('source');
    assert.equal(await root.getAttribute('aria-pressed'),'true');
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'original');
    await p.locator('#dismiss').click();await p.locator('#clearSelection').click();
    const v=await p.locator('#viewport').boundingBox();
    await p.mouse.click(v.x+v.width-4,v.y+v.height-4,{button:'right'});
    const menuRect=await p.locator('#quickMenu').boundingBox();
    assert(menuRect.x+menuRect.width<=1400&&menuRect.y+menuRect.height<=940);
    await menu('fit');
    assert.equal(await position(),before);
    assert.deepEqual(errors,[]);assert.equal(await p.locator('html').getAttribute('data-reader'),'ready');
    console.log(file,counts,'OK');
  }finally{await context.close()}
}
(async()=>{
  const files=process.argv.slice(2);assert(files.length,'Pass generated HTML paths');
  const browser=await chromium.launch({headless:true,executablePath:process.env.SHELL_EXE||undefined});
  try{
    for(const file of files)await visit(browser,file);
    for(const fault of ['memory','timeout'])await visit(browser,files[0],fault);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
