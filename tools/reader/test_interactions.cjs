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
  async function anchored(id,activate){
    const snapshot=()=>node(id).evaluate(el=>{
      const r=el.getBoundingClientRect(),v=document.getElementById('viewport');
      return [document.getElementById('board').style.transform,v.scrollLeft,v.scrollTop,r.x+r.width/2,r.y+r.height/2];
    });
    const before=await snapshot();
    await activate();await frame();
    const after=await snapshot();
    assert.deepEqual(after.slice(0,3),before.slice(0,3),'Camera changed on '+id);
    assert(Math.hypot(after[3]-before[3],after[4]-before[4])<.2,'Card moved on '+id);
  }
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
  const move=el('#moveNodes');
  async function toggleMovement(enabled){
    const before=await state();
    await move.click();
    assert.equal(await move.getAttribute('aria-pressed'),String(enabled));
    assert.deepEqual(await state(),before,'Changing drag mode disturbed the view');
  }
  async function panFromCard(button='left'){
    const before=await state(),card=await node(root).boundingBox();
    const x=card.x+card.width/2,y=card.y+card.height/2;
    const selection=await el('#detail').innerText();
    await p.mouse.move(x,y);await p.mouse.down({button});
    await p.mouse.move(x+29,y-18,{steps:4});await frame();
    assert.equal(await el('.beingMoved').count(),0);
    await p.mouse.up({button});await frame();
    const after=await state(),current=await node(root).boundingBox();
    assert.notEqual(after[0],before[0],'Drag did not pan the graph');
    assert.deepEqual(after.slice(1),before.slice(1),'Pan moved a node or changed a dependency');
    assert.equal(await el('#detail').innerText(),selection);
    assert(Math.abs(current.x-card.x-29)<.1&&Math.abs(current.y-card.y+18)<.1,'Pan distance changed with zoom');
    await el(before[4].length?'#fitFocus':'#fit').click();
    assert.deepEqual(await state(),before);
  }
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
    assert.equal(await move.getAttribute('aria-pressed'),'false');
    await panFromCard();
    await toggleMovement(true);
    await panFromCard('middle');
    await interrupt('blur');
    await toggleMovement(false);
    const wide=await el('#viewport').boundingBox();
    assert(await el('#focusBar').isHidden());
    const overview=await state();
    await anchored(root,()=>node(root).tap());
    assert.deepEqual(await levels(),[root]);
    await anchored(root,()=>node(root).tap());
    assert.deepEqual(await state(),overview,'Tapping the only level did not restore the original view');
    assert(await el('#focusBar').isHidden());
    await anchored(root,()=>node(root).tap());
    assert(await el('#inspector').isHidden()&&await el('#focusBar').isVisible());
    assert.deepEqual(await el('#viewport').boundingBox(),wide,'Left click shrank the graph');
    assert.deepEqual(await levels(),[root]);
    await el('#fitFocus').click();await frame();
    await panFromCard();
    await toggleMovement(true);
    const expected=child?[root,child]:[root];
    if(child){
      const parent=await state();
      await anchored(child,()=>node(child).click());
      assert.deepEqual(await levels(),expected);
      await anchored(child,()=>node(child).click());
      assert.deepEqual(await state(),parent,'Clicking the newest node did not undo exactly one level');
      await anchored(child,()=>node(child).click());
      await anchored(root,()=>node(root).click());
      assert.deepEqual(await levels(),expected,'Selecting an earlier node undid a level');
      await anchored(child,()=>node(child).click());
      assert.deepEqual(await state(),parent,'Revisiting an earlier node broke undo');
      await anchored(child,()=>node(child).click());
    }
    assert.deepEqual(await levels(),expected);
    assert.equal(await move.getAttribute('aria-pressed'),'true');
    await el('#fitFocus').click();await frame();
    await interrupt('Escape');
    await interrupt('pointercancel');
    await toggleMovement(false);
    await panFromCard();
    assert(await el('#inspector').isHidden(),'Nested inputs opened Source');
    const focusedState=await state();
    await anchored(child||root,()=>node(child||root).click({button:'right'}));
    assert(await el('#inspector').isVisible()&&await el('#quickMenu').isHidden());
    assert.equal(await el('#detail .kicker span').first().textContent(),data[child||root].id);
    assert.deepEqual(await state(),focusedState,'Opening Source changed the graph');
    await el('#magnify').click();
    await p.keyboard.press('Escape');await frame();
    assert.deepEqual(await levels(),expected);
    assert.equal(await el('dialog[open]').count(),0);
    await el('#dismiss').click();await frame();
    assert(await el('#inspector').isHidden());
    assert.deepEqual(await el('#viewport').boundingBox(),wide);
    assert.deepEqual(await state(),focusedState,'Closing Source lost a level or changed the camera');
    if(child){
      await anchored(root,()=>node(root).click({button:'right'}));
      assert.equal(await el('#detail .kicker span').first().textContent(),data[root].id);
      await p.keyboard.press('Escape');await frame();
      assert(await el('#inspector').isHidden());
      assert.deepEqual(await state(),focusedState,'Inspecting an earlier level changed the layout');
    }
    await el('#clearSelection').click();
    assert.equal(await camera(),initial);
    assert.equal(await el('#focusScope').getAttribute('data-value'),'original');
    const box=await node(root).boundingBox();
    await p.mouse.move(box.x+box.width/2,box.y+box.height/2);
    await p.mouse.wheel(0,-250);await frame();
    await p.mouse.down();
    await p.mouse.move(wide.x+wide.width/2,wide.y+wide.height/2,{steps:5});
    await p.mouse.up();await frame();
    const custom=await camera();
    assert.notEqual(custom,initial);
    await anchored(root,()=>node(root).click());
    assert.deepEqual(await levels(),[root]);
    await anchored(root,()=>node(root).click({modifiers:['Shift']}));
    assert.deepEqual(await levels(),[root]);
    await el('#dismiss').click();
    await anchored(root,()=>node(root).click());
    assert.deepEqual(await levels(),[]);
    assert.equal(await camera(),custom,'Clicking the first node again lost the manual view');
    assert.equal(await el('#focusScope').getAttribute('data-value'),'original');
    await anchored(root,()=>node(root).click());
    await el('#clearSelection').click();
    assert.equal(await camera(),custom,'Clear lost the manual view');
    // Place the card where the selection toolbar normally appears. A second
    // physical click at the same pixel must still reach the card.
    const edgeX=wide.x+wide.width/2,edgeY=wide.y+wide.height-26;
    const current=await node(root).boundingBox();
    await p.mouse.move(current.x+current.width/2,current.y+current.height/2);
    await p.mouse.down();await p.mouse.move(edgeX,edgeY,{steps:5});await p.mouse.up();
    const atEdge=await state();
    await anchored(root,()=>p.mouse.click(edgeX,edgeY));
    assert.deepEqual(await levels(),[root]);
    assert.equal(await p.evaluate(([x,y])=>document.elementFromPoint(x,y).closest('[data-node]')?.dataset.node,
      [edgeX,edgeY]),root,'Selection toolbar intercepted a repeat click');
    await anchored(root,()=>p.mouse.click(edgeX,edgeY));
    assert.deepEqual(await state(),atEdge);
    await p.keyboard.press('/');
    await el('#hits [data-to="'+root+'"]').click();
    assert(await el('#inspector').isVisible());
    assert.deepEqual(await levels(),[],'Find incorrectly opened a level');
    await el('#dismiss').click();await el('#clearSelection').click();await el('#fit').click();
    await node(root).focus();
    await p.keyboard.press('Enter');
    assert.deepEqual(await levels(),[root]);
    await el('#fitFocus').click();await frame();
    if(child)await anchored(child,()=>node(child).click());
    const sizes=[[320,540],[390,844],[536,720],[740,360],[812,440],[836,540],[1024,650],[1360,920],[1440,950],[1822,950]];
    for(const [width,height] of sizes){
      await p.setViewportSize({width,height});await frame();
      await el('#fitFocus').click();await frame();
      assert.deepEqual(await levels(),expected);
      await p.evaluate(()=>{
        const v=document.getElementById('viewport').getBoundingClientRect();
        const toggle=document.getElementById('moveNodes').getBoundingClientRect();
        const bar=document.querySelector('header').getBoundingClientRect();
        if(bar.height>(innerWidth>835?44:76)||v.top!==bar.bottom||document.body.scrollWidth>innerWidth)
          throw Error('Toolbar consumed extra space at '+innerWidth);
        const controls=[...document.querySelectorAll('header button,header label,header a')].map(c=>c.getBoundingClientRect());
        if(toggle.width<30||controls.some((b,i)=>b.width<20||b.left<0||b.right>innerWidth+1||b.top<0||b.bottom>bar.bottom||
          controls.slice(i+1).some(c=>Math.min(c.right,b.right)-Math.max(c.left,b.left)>1&&Math.min(c.bottom,b.bottom)-Math.max(c.top,b.top)>1)))
          throw Error('Clipped or overlapping toolbar control at '+innerWidth);
        const dock=document.getElementById('focusBar').getBoundingClientRect();
        const controlsRow=document.querySelector('.dockScroll');
        if(!dock.width||dock.left<0||dock.right>innerWidth+1||dock.bottom>v.bottom||controlsRow.scrollWidth>controlsRow.clientWidth+1)
          throw Error('Unreachable selection control at '+innerWidth);
        const pdf=document.querySelector('a.open').getBoundingClientRect();
        if(pdf.right>innerWidth+1||pdf.top<0||pdf.bottom>innerHeight||v.width<1||v.height<1)
          throw Error('Unusable view at '+innerWidth);
        for(const e of document.querySelectorAll('[data-node]:not(.indirectNode):not(.contextNode)')){
          const b=e.getBoundingClientRect();
          if(!(b.width>0&&b.height>0&&b.x>=v.x-1&&b.y>=v.y-1&&b.right<=v.right+1&&b.bottom<=dock.top+1))
            throw Error('Off-screen focused node '+e.dataset.node+' at '+innerWidth);
        }
      });
      if(width===320||width===1360){
        const before=await state();
        await el(width===320?'#legendToggle':'#noteTitle').click();
        assert(await el('#noteInfo').isVisible());
        assert.equal(await el('#noteInfo p').textContent(),await el('#noteTitle span').textContent());
        assert.equal(await el('#noteInfo .legend span').count(),4);
        await p.keyboard.press('Escape');await frame();
        assert(await el('#noteInfo').isHidden());
        assert(await el('#inspector').isHidden());
        assert.deepEqual(await state(),before,'Title and legend disturbed the graph');
        await el('#sourceToggle').click();await frame();
        assert(await el('#inspector').isVisible());
        await el('#dismiss').click();await frame();
        assert.deepEqual(await state(),before,'Source disturbed a resized graph');
      }
    }
    await p.keyboard.press('Escape');
    assert(await el('#inspector').isHidden()&&await el('#focusBar').isHidden());
    assert.equal(await el('html').getAttribute('data-reader'),'ready');
    assert.deepEqual(errors,[]);
    console.log(file,'click to undo, bottom-edge clicks, pan, node dragging, interrupted drags, touch, keyboard, find, independent Source panel and compact toolbar at',sizes.length,'viewport sizes OK');
  }finally{await p.close()}
}
(async()=>{
  const files=process.argv.slice(2);assert(files.length,'Pass generated HTML paths');
  const browser=await chromium.launch({headless:true,executablePath:process.env.SHELL_EXE||undefined});
  try{for(const file of files)await exercise(browser,file)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
