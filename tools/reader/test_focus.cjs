// Run serially. The reduced graph lives only in a disposable offline page.
const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
const {pathToFileURL}=require('node:url'),path=require('node:path');
function upstream(data,k){
  const nodes=new Set([k]);
  for(const id of nodes)for(const parent of data[id].needs)nodes.add(parent);
  return nodes;
}
async function ready(p){
  await p.waitForFunction(()=>document.documentElement.dataset.reader,undefined,{timeout:22000});
  assert.equal(await p.locator('html').getAttribute('data-reader'),'ready');
}
const inspect=(page,id)=>page.locator('[data-node="'+id+'"]').dispatchEvent('click',{shiftKey:true});
async function blankCanvas(p,pan=false){
  const state=()=>p.evaluate(()=>({
    camera:document.querySelector('#board').style.transform,
    scope:document.querySelector('#focusScope').dataset.value,
    source:document.querySelector('#inspector').hidden?null:document.querySelector('#detail').innerText,
    history:document.querySelector('#back').disabled,
    selection:document.querySelector('[data-node][aria-pressed=true]')?.dataset.node,
    levels:[...document.querySelectorAll('[data-level-key]')].map(el=>el.dataset.levelKey),
    cards:[...document.querySelectorAll('[data-box]')].map(el=>el.style.transform),
    pins:document.querySelector('#pinList').innerText,
    links:[...document.querySelectorAll('[data-focus-link]')].map(el=>[el.dataset.focusLink,el.getAttribute('class'),el.lastChild.getAttribute('d')])
  }));
  const findBlank=()=>p.locator('#viewport').evaluate(el=>{
    const v=el.getBoundingClientRect();
    for(let y=Math.ceil(v.top)+9;y<v.bottom-32;y+=19)for(let x=Math.ceil(v.left)+9;x<v.right-48;x+=19){
      const hit=document.elementFromPoint(x,y);
      if(el.contains(hit)&&!hit.closest('button,[data-box],[data-edge]'))return [x,y];
    }
    throw Error('No blank canvas available');
  });
  const before=await state();
  const [x,y]=await findBlank();
  await p.mouse.click(x,y);
  assert.deepEqual(await state(),before,'Background click changed the view');
  if(pan){
    await p.mouse.move(x,y);await p.mouse.down();
    await p.mouse.move(x+32,y+17,{steps:4});await p.mouse.up();
    const after=await state();
    assert.notEqual(after.camera,before.camera);
    assert.deepEqual({...after,camera:before.camera},before,'Panning changed the selection or layout');
    // A card may now occupy the original screen coordinates.
    const [nextX,nextY]=await findBlank();
    await p.mouse.click(nextX,nextY);
    assert.deepEqual(await state(),after,'Background click reset the panned view');
  }
}
async function graph(p,ids){
  return p.evaluate(ids=>{
    const set=new Set(ids),pos={},indirect={},lines={},all=[],focus=[],others=[];
    for(const el of document.querySelectorAll('[data-box]')){
      const id=el.dataset.box,m=new DOMMatrix(getComputedStyle(el).transform);
      const x=el.offsetLeft+m.e,y=el.offsetTop+m.f,w=el.offsetWidth,h=el.offsetHeight;
      if(all.some(([l,t,r,b])=>l<x+w&&r>x&&t<y+h&&b>y))throw Error('Card overlap at '+id);
      all.push([x,y,x+w,y+h]);
      if(set.has(id)){pos[id]=[x,y,w,h];focus.push(x+w)}
      else if(el.classList.contains('indirectNode'))indirect[id]=[x,y,w,h];
      else others.push(x);
    }
    if(document.querySelector('#board.directView')){
      const y=Math.min(...Object.values(pos).map(v=>v[1])),b=Math.max(...Object.values(pos).map(v=>v[1]+v[3]));
      for(const el of document.querySelectorAll('[data-box]')){
        const id=el.dataset.box;
        if((set.has(id)||id in indirect)===el.classList.contains('contextNode'))throw Error('Wrong context set');
        if(set.has(id))continue;
        if(id in indirect){
          if(indirect[id][1]+indirect[id][3]>=y)throw Error('Indirect node inside primary layout');
          if(!el.querySelector('.pdfBlock'))throw Error('Missing original statement '+id);
          continue;
        }
        const t=el.offsetTop+new DOMMatrix(getComputedStyle(el).transform).f;
        if(t<b&&t+el.offsetHeight>y)throw Error('Secondary card entered the reading area');
        if(!el.offsetWidth||!el.offsetHeight||!el.dataset.ref||el.scrollWidth>el.clientWidth+1)
          throw Error('Hidden or clipped context label '+el.dataset.box);
      }
    }else if(Math.max(...focus)>=Math.min(...others))throw Error('Focus and other cards interleaved');
    for(const el of document.querySelectorAll('[data-focus-link]')){
      lines[el.dataset.focusLink]=el.lastChild.getAttribute('d');
    }
    return {pos,indirect,lines};
  },[...ids]);
}
async function check(browser,file){
  const html=fs.readFileSync(file,'utf8'),segment=/const data=(.+?),runs=/;
  const data=JSON.parse(html.match(segment)[1]);
  const roots=Object.keys(data).filter(k=>data[k].role==='Clause');
  const first=roots.find(k=>upstream(data,k).size<Object.keys(data).length)||roots[0];
  assert(first,'A result is required');
  const left=upstream(data,first),expected=[...left].flatMap(k=>data[k].needs.map(s=>s+'/'+k)).sort();
  const context=await browser.newContext({offline:true,viewport:{width:1440,height:950}});
  const errors=[];
  try{
    const open=async(original)=>{
      const p=await context.newPage();
      p.on('pageerror',e=>errors.push(e.message));
      p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
      if(original)await p.goto(pathToFileURL(path.resolve(file)).href);
      else{
        const sub=Object.fromEntries(Object.entries(data).filter(([k])=>left.has(k)).map(([k,r])=>
          [k,original===null&&k!==first?{...r,needs:[]}:r]));
        await p.setContent(html.replace(segment,()=> 'const data='+JSON.stringify(sub).replaceAll('<','\\u003c')+',runs='));
      }
      await ready(p);
      await inspect(p,first);
      return p;
    };
    const p=await open(true);
    const snapshot=page=>page.evaluate(()=>[document.getElementById('board').style.transform,
      ...[...document.querySelectorAll('[data-box]')].map(el=>el.style.transform),
      ...[...document.querySelectorAll('[data-link] .line')].map(el=>el.getAttribute('d'))]);
    const focus={check:()=>p.locator('#focusScope [data-value=full]').click(),
      uncheck:()=>p.locator('#focusScope [data-value=original]').click()};
    const saved=await snapshot(p);
    await blankCanvas(p);
    await focus.check();
    await blankCanvas(p);
    const checkView=async ids=>p.evaluate(ids=>{
      const wanted=new Set(ids),v=document.querySelector('#viewport').getBoundingClientRect();
      const direct=document.querySelector('#board.directView');
      for(const el of document.querySelectorAll('[data-box]')){
        const b=el.getBoundingClientRect();
        if(wanted.has(el.dataset.box)){
          if(b.left<v.left-1||b.right>v.right+1||b.top<v.top-1||b.bottom>v.bottom+1)
            throw Error('Focus clipped '+el.dataset.box);
        }else if(!direct&&b.left<v.right-1)throw Error('Unrelated card in focus '+el.dataset.box);
      }
    },[...ids]);
    await checkView(left);
    const full=await graph(p,left);
    assert.deepEqual(Object.keys(full.lines).sort(),expected);
    assert.equal(Object.keys(full.pos).length,left.size);
    async function directLayout(k){
      const roots=data[k].needs,ids=new Set([k,...roots]);
      await p.locator('#focusScope [data-value=inputs]').click();
      await checkView(ids);
      const only=await graph(p,ids);
      const classes=await p.locator('.contextNode').evaluateAll(items=>items.map(el=>[
        el.dataset.box,el.dataset.ref,el.classList.contains('consumer')]));
      const parents=upstream(data,k);
      assert.deepEqual(classes,Object.keys(data).filter(id=>!parents.has(id)).map(id=>[
        id,data[id].id,data[id].needs.includes(k)]));
      const other=[...parents].filter(id=>!ids.has(id));
      assert.deepEqual(Object.keys(only.indirect).sort(),other.sort());
      for(const id of other)for(const input of data[id].needs){
        if(!ids.has(input))assert(only.indirect[input][1]+only.indirect[input][3]<only.indirect[id][1]);
      }
      const all=[...parents].flatMap(id=>data[id].needs.map(s=>s+'/'+id)).sort();
      const visible=()=>p.locator('[data-focus-link]:not(.quiet)').evaluateAll(els=>els.map(el=>el.dataset.focusLink).sort());
      assert.deepEqual(Object.keys(only.lines).sort(),all);
      assert.deepEqual(await visible(),all);
      assert.equal(await p.locator('[data-focus-link].secondaryLink').count(),all.length-roots.length);
      assert.equal(await p.locator('.directUse').count(),0);
      assert.equal(await p.locator('#focusCount').innerText(),roots.length+' direct · '+other.length+' indirect');
      for(const id of roots)assert(only.pos[id][1]+only.pos[id][3]<only.pos[k][1]);
      if(roots.length===2){
        const [a,b]=roots.map(id=>only.pos[id]);
        assert(Math.abs(a[1]+a[3]/2-b[1]-b[3]/2)<=1);
      }
      if(all.length>roots.length){
        await p.locator('#fitUpstream').click();
        await checkView(parents);
        await p.locator('#fitFocus').click();
        await checkView(ids);
      }
      await p.locator('#direct').check();
      assert.deepEqual(await visible(),roots.map(s=>s+'/'+k).sort());
      await p.locator('#direct').uncheck();
      assert.deepEqual(await visible(),all);
      assert.deepEqual(await graph(p,ids),only);
      await p.locator('#focusScope [data-value=full]').click();
      assert(!await p.locator('#direct').isChecked()&&await p.locator('#direct').isEnabled());
      assert.equal(await p.locator('.contextNode').count(),0);
      return only;
    }
    const primary=await directLayout(first);
    assert.deepEqual(await graph(p,left),full);
    await p.locator('#direct').check();
    assert.equal(await p.locator('[data-focus-link]:not(.quiet)').count(),data[first].needs.length);
    assert.deepEqual(await graph(p,left),full);
    await p.locator('#direct').uncheck();
    await p.locator('#pin').click();
    const next=roots.find(k=>k!==first)||data[first].needs[0];
    if(next){
      const scale=await p.locator('#actual').innerText();
      await inspect(p,next);
      assert.equal(await p.locator('#actual').innerText(),scale);
      assert.equal(await p.locator('[data-focus-link].pinnedWire').count(),expected.length);
      await p.locator('#back').click();
    }
    await p.locator('#clearPins').click();
    await p.locator('#fitFocus').click();
    await checkView(left);
    await p.locator('#moveNodes').click();
    const box=await p.locator('[data-node="'+first+'"]').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x-42,y-6,{steps:3});await p.mouse.up();
    assert(await p.locator('#resetLayout').isEnabled());
    await p.locator('#resetLayout').click();
    await p.locator('#moveNodes').click();
    assert.deepEqual(await graph(p,left),full);
    await focus.uncheck();
    assert.deepEqual(await snapshot(p),saved);
    assert.equal(await p.locator('[data-focus-link]').count(),0);
    for(const k of roots.filter(k=>k!==first)){
      await inspect(p,k);
      await focus.check();
      const ids=upstream(data,k);
      await checkView(ids);
      const rendered=await graph(p,ids);
      assert.deepEqual(Object.keys(rendered.lines).sort(),[...ids].flatMap(t=>data[t].needs.map(s=>s+'/'+t)).sort());
      await directLayout(k);
      await focus.uncheck();
    }
    // Include a real middle node with grandparents and co-parents, and a
    // source which can have users even when it has no prerequisites.
    const children=k=>Object.keys(data).filter(t=>data[t].needs.includes(k));
    const middle=Object.keys(data).find(k=>data[k].needs.length&&children(k).some(t=>children(t).length&&data[t].needs.length>1));
    const source=Object.keys(data).find(k=>!data[k].needs.length&&children(k).length);
    for(const k of [middle,source].filter(Boolean)){
      const parents=upstream(data,k),uses=children(k),ids=new Set([...parents,...uses]);
      const out=uses.map(t=>k+'/'+t);
      const links=[...out,...[...parents].flatMap(t=>data[t].needs.map(s=>s+'/'+t))].sort();
      await inspect(p,k);
      const actual=await p.locator('[data-link]:not(.quiet)').evaluateAll(els=>els.map(el=>el.dataset.link).sort());
      assert.deepEqual(actual,links);
      assert.deepEqual(await p.locator('.directUse').evaluateAll(els=>els.map(el=>el.dataset.box).sort()),uses.sort());
      await focus.check();
      await checkView(ids);
      const local=await graph(p,ids);
      assert.deepEqual(Object.keys(local.lines).sort(),links);
      const [x,y,w,h]=local.pos[k];
      for(const id of uses)assert(local.pos[id][1]>y+h);
      await p.locator('#direct').check();
      const direct=await p.locator('[data-focus-link]:not(.quiet)').evaluateAll(els=>els.map(el=>el.dataset.focusLink).sort());
      assert.deepEqual(direct,[...out,...data[k].needs.map(i=>i+'/'+k)].sort());
      await p.locator('#direct').uncheck();
      await directLayout(k);
      await focus.uncheck();
    }
    const ids=new Set([first,...data[first].needs]);
    await p.locator('[data-node="'+first+'"]').evaluate(el=>el.click());
    assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'inputs');
    await blankCanvas(p);
    await p.locator('#fit').click();
    await checkView(new Set(Object.keys(data)));
    await p.locator('#fitFocus').click();
    assert.deepEqual(await graph(p,ids),primary);
    const contextKey=await p.evaluate(()=>{
      const v=document.querySelector('#viewport').getBoundingClientRect();
      return [...document.querySelectorAll('.contextNode')].find(el=>{
        const b=el.getBoundingClientRect();
        return b.left>=v.left&&b.top>=v.top&&b.bottom<=v.bottom&&b.right<=v.right;
      })?.dataset.box;
    });
    if(contextKey){
      const zoom=await p.locator('#actual').innerText();
      await p.locator('[data-node="'+contextKey+'"]').click({modifiers:['Shift']});
      assert.equal(await p.locator('#actual').innerText(),zoom);
      assert.equal(await p.locator('.active[data-box]').getAttribute('data-box'),contextKey);
      await p.locator('#back').click();
      assert.deepEqual(await graph(p,ids),primary);
    }
    // Choose the chain from the note's own declarations. Exercise the
    // default left click and the context menu, including mixed shared/new inputs.
    const chain=roots.flatMap(a=>data[a].needs.flatMap(b=>data[b].needs
      .filter(c=>data[c].needs.length&&!data[a].needs.includes(c)).map(c=>[a,b,c])))[0];
    if(chain){
      await focus.uncheck();
      await p.locator('#dismiss').click();await p.locator('#clearSelection').click();
      await p.locator('#fit').click();
      const node=id=>p.locator('[data-node="'+id+'"]');
      const action=async(id,op='inputs')=>{
        await node(id).click({button:'right',timeout:4000});
        assert(await p.locator('#inspector').isVisible());
        await p.locator('#dismiss').click();
        await p.locator('#moreActions').click();
        await p.locator('#quickMenu [data-action="'+op+'"]').click({timeout:3000});
      };
      // Compare the actual projection, including the layout's local origin.
      const view=()=>node(chain[0]).evaluate(el=>{
        const r=el.getBoundingClientRect();
        return [r.x,r.y,r.width,r.height].map(n=>Math.round(n*10));
      });
      async function expand(id){
        const position=()=>node(id).evaluate(el=>{
          const r=el.getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2,document.getElementById('board').style.transform];
        });
        const [x,y,camera]=await position();
        await node(id).click();
        const [u,v,next]=await position();
        assert.equal(next,camera,'Expansion changed the camera for '+id);
        assert(Math.hypot(u-x,v-y)<.2,'Expansion moved '+id);
        await p.locator('#fitFocus').click();
      }
      const directEdges=levels=>levels.flatMap(id=>data[id].needs.map(t=>t+'/'+id)).sort();
      async function nested(levels,prev){
        const core=new Set(levels.flatMap(id=>[id,...data[id].needs]));
        const up=new Set(levels.flatMap(id=>[...upstream(data,id)]));
        assert.deepEqual(await p.locator('[data-level-key]').evaluateAll(bs=>bs.map(b=>b.dataset.levelKey)),levels);
        assert.equal(await p.locator('[data-box]').count(),Object.keys(data).length);
        const snap=await graph(p,core);
        assert.deepEqual(Object.keys(snap.indirect).sort(),[...up].filter(id=>!core.has(id)).sort());
        assert.deepEqual(Object.keys(snap.lines).sort(),directEdges([...up]));
        const bright=await p.locator('[data-focus-link]:not(.secondaryLink):not(.quiet)')
          .evaluateAll(els=>els.map(e=>e.dataset.focusLink).sort());
        assert.deepEqual(bright,directEdges(levels));
        assert.equal(await p.locator('[data-focus-link].quiet').count(),0);
        if(prev){
          for(const [id,pos] of Object.entries(prev.pos))assert.deepEqual(snap.pos[id],pos,'Earlier card moved '+id);
          for(const edge of prev.bright)assert.equal(snap.lines[edge],prev.lines[edge],'Earlier curve changed '+edge);
        }
        return {...snap,bright,camera:await view()};
      }
      const [a,b,c]=chain;
      await expand(a);
      const one=await nested([a]);
      await expand(b);
      const two=await nested([a,b],one);
      await expand(c);
      const three=await nested(chain,two);
      await checkView(new Set(Object.keys(three.pos)));
      // A card click must restore the same layout, routes and camera as Undo level.
      await node(c).click();
      assert.deepEqual(await nested([a,b]),two);
      await node(b).click();
      assert.deepEqual(await nested([a]),one);
      await node(a).click();
      assert.equal(await p.locator('[data-level-key]').count(),0);
      assert.equal(await p.locator('#focusScope').getAttribute('data-value'),'original');
      for(const id of chain)await expand(id);
      assert.deepEqual(await nested(chain),three);
      await blankCanvas(p,true);
      await p.locator('#fitFocus').click();
      await p.locator('#direct').check();
      assert.deepEqual(await p.locator('[data-focus-link]:not(.quiet)').evaluateAll(els=>els.map(e=>e.dataset.focusLink).sort()),three.bright);
      await p.locator('#direct').uncheck();
      await p.locator('#back').click();
      assert.deepEqual(await nested([a,b]),two);
      await p.locator('#undoLevel').click();
      assert.deepEqual(await nested([a]),one);
      await p.locator('#moveNodes').click();
      const card=await node(a).boundingBox(),mx=card.x+card.width/2,my=card.y+card.height/2;
      await p.mouse.move(mx,my);await p.mouse.down();await p.mouse.move(mx+31,my-6,{steps:4});await p.mouse.up();
      assert(await p.locator('#resetLayout').isEnabled());
      await p.locator('#moveNodes').click();
      await p.locator('#fitFocus').click();
      const moved=await nested([a]);
      await node(b).click({modifiers:['Shift']});
      assert.deepEqual(await nested([a]),moved);
      await p.locator('#dismiss').click();
      assert.deepEqual(await nested([a]),moved);
      await p.locator('#focusScope [data-value=inputs]').click();
      const expanded=await nested([a,b],moved);
      await action(c);
      await nested(chain,expanded);
      await node(b).click();
      await nested(chain,expanded);
      await p.locator('[data-level-key]').first().click();
      await p.locator('#fitFocus').click();
      await p.locator('#pin').click();
      await p.locator('#fitFocus').click();
      await action(c);
      assert.equal(await p.locator('[data-focus-link].pinnedWire').count(),data[a].needs.length);
      await blankCanvas(p);
      await p.locator('#clearPins').click();
      await p.locator('#fitFocus').click();
      const fourth=Object.keys(three.pos).find(id=>!chain.includes(id)&&data[id].needs.length);
      if(fourth){
        await expand(fourth);
        await nested([...chain,fourth],expanded);
        await p.locator('#undoLevel').click();
      }
      const other=roots.find(id=>!chain.includes(id)&&data[id].needs.some(s=>s in three.pos));
      if(other){
        await p.locator('#fit').click();
        await expand(other);
        await nested([...chain,other],expanded);
        await p.locator('#undoLevel').click();await p.locator('#fitFocus').click();
      }
      await action(a,'restart');
      assert.deepEqual(await nested([a]),one);
      await focus.uncheck();
      assert.equal(await p.locator('[data-level],[data-level-key]').count(),0);
      console.log('Left click, blank canvas, pan, nested levels',chain.join(' > '),'fourth',!!fourth,'shared',!!other,'OK');
    }
    await p.close();
    const q=await open(false);
    await q.locator('#focusScope [data-value=full]').click();
    assert.deepEqual(await graph(q,left),full,'Unrelated nodes changed positions or routes');
    await q.locator('#focusScope [data-value=inputs]').click();
    assert.deepEqual(await graph(q,ids),primary,'Context affected the direct layout');
    const camera=await q.locator('#board').evaluate(el=>el.style.transform);
    await q.close();
    // Suppress every secondary dependency in a temporary copy. The
    // selection and direct inputs must retain the exact same geometry.
    const bare=await open(null);
    await bare.locator('#focusScope [data-value=inputs]').click();
    const star=await graph(bare,ids);
    assert.deepEqual(star.indirect,{});
    assert.deepEqual(star.pos,primary.pos);
    assert.equal(await bare.locator('#board').evaluate(el=>el.style.transform),camera);
    for(const s of data[first].needs)assert.equal(star.lines[s+'/'+first],primary.lines[s+'/'+first]);
    assert.deepEqual(errors,[]);
    console.log(file,first,left.size,expected.length,'isolated layout, pins, drag, restore OK');
  }finally{await context.close()}
}
(async()=>{
  const files=process.argv.slice(2);assert(files.length,'Pass generated HTML paths');
  const browser=await chromium.launch({headless:true,executablePath:process.env.SHELL_EXE||undefined});
  try{for(const file of files)await check(browser,file)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
