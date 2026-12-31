// Offline regression for interrupted gestures, layout switches and small screens.
const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');

async function exercise(browser,file){
  const html=fs.readFileSync(file,'utf8');
  const data=JSON.parse(html.match(/const data=(.+?),runs=/)[1]);
  const ids=Object.keys(data);
  const root=ids.find(k=>data[k].role==='Clause'&&data[k].needs.length)||
    ids.find(k=>data[k].needs.length)||ids[0];
  const child=data[root].needs[0];
  const errors=[],p=await browser.newPage({offline:true,hasTouch:true,viewport:{width:1360,height:920}});
  const el=s=>p.locator(s),node=k=>el('[data-node="'+k+'"]');
  const camera=()=>el('#board').evaluate(b=>b.style.transform);
  const levels=()=>el('[data-level-key]').evaluateAll(list=>list.map(e=>e.dataset.levelKey));
  const frame=()=>p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  const state=()=>p.evaluate(()=>{
    const all=s=>[...document.querySelectorAll(s)];
    return [document.getElementById('board').style.transform,
      document.getElementById('resetLayout').disabled,
      all('[data-box]').map(e=>Array.from(new DOMMatrix(getComputedStyle(e).transform).toFloat64Array())),
      all('#wires .line').map(e=>e.getAttribute('d')),
      all('[data-level-key]').map(e=>e.dataset.levelKey)];
  });
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  p.setDefaultTimeout(6000);
  async function interrupt(how){
    const box=await node(root).boundingBox(),v=await el('#viewport').boundingBox();
    const before=await state();
    await p.mouse.move(box.x+box.width/2,box.y+box.height/2);
    if(how==='pointercancel')await p.evaluate(()=>{
      window.addEventListener('pointerdown',e=>{window.testPointer=e.pointerId},{once:true});
    });
    await p.mouse.down();
    await p.mouse.move(v.x+10,v.y+v.height/2,{steps:4});
    await frame();
    assert(await node(root).evaluate(e=>e.classList.contains('beingMoved')));
    assert.notEqual(await camera(),before[0],'Expected auto-pan near the edge');
    if(how==='Escape')await p.keyboard.press('Escape');
    else if(how==='blur')await p.evaluate(()=>window.dispatchEvent(new Event('blur')));
    else await p.evaluate(()=>{
      const v=document.getElementById('viewport');
      v.dispatchEvent(new PointerEvent('pointercancel',{bubbles:true,pointerId:window.testPointer,pointerType:'mouse'}));
    });
    await frame();
    assert.equal(await el('.beingMoved,#viewport.moving').count(),0,how);
    assert.deepEqual(await state(),before,how+' did not restore the graph');
    await p.mouse.up();await frame();
    assert.deepEqual(await state(),before,how+' left a pending drag or click');
  }
  try{
    await p.goto(pathToFileURL(path.resolve(file)).href);
    await p.waitForFunction(()=>document.documentElement.dataset.reader,undefined,{timeout:23000});
    assert.equal(await el('html').getAttribute('data-reader'),'ready');
    await frame();
    const initial=await camera();
    await el('#fit').click();
    assert.equal(await camera(),initial,'Progress message affected the first fit');
    await interrupt('blur');
    await node(root).tap();
    assert.deepEqual(await levels(),[root]);
    if(child)await node(child).click();
    const expected=child?[root,child]:[root];
    assert.deepEqual(await levels(),expected);
    await interrupt('Escape');
    await interrupt('pointercancel');
    await el('#magnify').click();
    await p.keyboard.press('Escape');await frame();
    assert.deepEqual(await levels(),expected);
    assert.equal(await el('dialog[open]').count(),0);
    await el('#dismiss').click();
    assert.equal(await camera(),initial);
    assert.equal(await el('#focusScope').getAttribute('data-value'),'original');
    await p.keyboard.press('/');
    await el('#hits [data-to="'+root+'"]').click();
    assert(await el('#inspector').isVisible());
    assert.deepEqual(await levels(),[],'Find incorrectly opened a level');
    await el('#dismiss').click();await el('#fit').click();
    await node(root).focus();
    await p.keyboard.press('Enter');
    assert.deepEqual(await levels(),[root]);
    if(child)await node(child).click();
    for(const [width,height] of [[320,540],[390,844],[740,360],[812,440],[1024,650],[1440,950]]){
      await p.setViewportSize({width,height});await frame();
      await el('#fitFocus').click();await frame();
      assert.deepEqual(await levels(),expected);
      await p.evaluate(()=>{
        const v=document.getElementById('viewport').getBoundingClientRect();
        const pdf=document.querySelector('a.open').getBoundingClientRect();
        if(pdf.right>innerWidth+1||pdf.top<0||pdf.bottom>innerHeight||v.width<1||v.height<1)
          throw Error('Unusable view at '+innerWidth);
        for(const e of document.querySelectorAll('[data-node]:not(.indirectNode):not(.contextNode)')){
          const b=e.getBoundingClientRect();
          if(!(b.width>0&&b.height>0&&b.x>=v.x-1&&b.y>=v.y-1&&b.right<=v.right+1&&b.bottom<=v.bottom+1))
            throw Error('Off-screen focused node '+e.dataset.node+' at '+innerWidth);
        }
      });
    }
    await p.keyboard.press('Escape');
    assert(await el('#inspector').isHidden());
    assert.equal(await el('html').getAttribute('data-reader'),'ready');
    assert.deepEqual(errors,[]);
    console.log(file,'interrupted drags, touch, keyboard, find and six viewport sizes OK');
  }finally{await p.close()}
}
(async()=>{
  const files=process.argv.slice(2);assert(files.length,'Pass generated HTML paths');
  const browser=await chromium.launch({headless:true,executablePath:process.env.SHELL_EXE||undefined});
  try{for(const file of files)await exercise(browser,file)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
