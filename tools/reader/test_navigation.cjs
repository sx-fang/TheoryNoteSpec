// Compare each overview inspection against a fresh traversal of the exported edge table.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const {pathToFileURL}=require('url'),assert=require('node:assert/strict');
async function verify(browser,file){
  const html=fs.readFileSync(file,'utf8');
  const data=JSON.parse(html.match(/const data=(.+?),runs=/)[1]);
  const p=await browser.newPage({offline:true,viewport:{width:1360,height:920}});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  try{
    await p.goto(pathToFileURL(path.resolve(file)).href);
    await p.waitForFunction(()=>document.documentElement.dataset.reader,undefined,{timeout:24000});
    assert.equal(await p.locator('html').getAttribute('data-reader'),'ready');
    const stats=await p.evaluate(data=>{
      const $=id=>document.getElementById(id);
      const ids=Object.keys(data),cards=[...document.querySelectorAll('[data-box]')];
      const wires=[...document.querySelectorAll('[data-link]')];
      const equal=(a,b,k,why)=>{
        if(JSON.stringify([...a].sort())!==JSON.stringify([...b].sort()))throw Error(k+' '+why);
      };
      let arrows=0,symbols=0,icons=0,fallback=0,fragments=0;
      const tables=new Map();
      function printFrame(root,k){
        const outer=root.querySelector('.printBlock'),parts=[...outer.querySelectorAll('.excerptPage')];
        const frame=outer.getScreenCTM(),box=outer.getBoundingClientRect();
        if(!box.width||parts.length!==data[k].rects.length)throw Error('Missing PDF block '+k);
        let prev=box.top,origin=null;
        for(const [i,el] of parts.entries()){
          const v=el.viewBox.baseVal,m=el.getScreenCTM();
          const top=m.f+m.d*v.y,bottom=top+m.d*v.height;
          origin??=m.e;
          if(Math.abs(m.e-origin)>.05||Math.abs(m.a-frame.a)>.001||Math.abs(m.d-frame.d)>.001||
              Math.abs(m.e+m.a*v.x-box.left)>.1||top<prev-.1||bottom>box.bottom+.1)
            throw Error('Misaligned, rescaled or overlapping fragment '+k+' / '+i);
          prev=bottom;
          if(root.dataset.node){
            fragments++;
            const page=data[k].rects[i][0];
            if(!tables.has(page))tables.set(page,$('sheet'+page).querySelectorAll('use'));
            for(const [a,b] of data[k].spans[i])for(let j=a;j<=b;j++){
              const glyph=tables.get(page)[j].getBBox();
              if(glyph.x<v.x-.01||glyph.y<v.y-.01||glyph.x+glyph.width>v.x+v.width+.01||
                 glyph.y+glyph.height>v.y+v.height+.01)throw Error('Clipped glyph '+k+' / '+j);
            }
          }
        }
      }
      $('actual').click();
      for(const card of cards){
        if(card.querySelector('.cardHead').getClientRects().length)throw Error('Repeated heading');
        printFrame(card,card.dataset.node);
      }
      const registrations=new Map();
      for(const k of ids){
        if(!$('inspector').hidden)$('dismiss').click();
        document.querySelector('[data-node="'+k+'"]').dispatchEvent(new MouseEvent('click',{bubbles:true,shiftKey:true}));
        if($('focusScope').dataset.value!=='original')throw Error('Inspection changed layout '+k);
        printFrame($('detail'),k);
        if(data[k].rects.length>1){
          $('magnify').click();printFrame($('large'),k);$('zoomClose').click();
        }
        const up=new Set([k]);
        for(const id of up)for(const t of data[id].needs)up.add(t);
        const uses=ids.filter(t=>data[t].needs.includes(k));
        equal(cards.filter(el=>!el.classList.contains('dim')).map(el=>el.dataset.box),
              new Set([...up,...uses]),k,'node set');
        equal(wires.filter(el=>el.classList.contains('outgoing')).map(el=>el.dataset.link),
              uses.map(t=>k+'/'+t),k,'direct users');
        equal(wires.filter(el=>!el.classList.contains('quiet')).map(el=>el.dataset.link),
              [...[...up].flatMap(t=>data[t].needs.map(s=>s+'/'+t)), ...uses.map(t=>k+'/'+t)],k,'arrows');
        arrows+=uses.length;
        const buttons=[...$('detail').querySelectorAll('button[data-glyph]')];
        equal(buttons.map(b=>b.dataset.glyph),Object.keys(data[k].symbols),k,'symbol coverage');
        for(const btn of buttons){
          const s=btn.dataset.glyph,dst=btn.dataset.to;
          if(dst!==data[k].symbols[s]||!data[dst].marks.includes(s))throw Error('Binding '+k+' '+s);
          symbols++;
          const use=btn.querySelector('use');
          if(use){
            const art=document.getElementById(use.href.baseVal.slice(1));
            if(!art)throw Error('Missing outline '+k+' '+s);
            icons++;
          }else{
            if(btn.querySelector('code')?.textContent!==s)throw Error('Wrong fallback '+k+' '+s);
            fallback++;
          }
        }
        for(const s of data[k].marks){
          if(!registrations.has(s))registrations.set(s,[]);
          registrations.get(s).push(k);
        }
        if(data[k].localRefs)for(const t of data[k].localRefs)
          if(!$('detail').querySelector('[data-to="'+t+'"]'))throw Error('Missing local reference '+t);
        const candidate=buttons.find(b=>b.dataset.to!==k);
        if(candidate){
          const target=candidate.dataset.to;candidate.click();
          if(!document.querySelector('[data-box="'+target+'"].active'))throw Error('Symbol jump '+target);
        }
      }
      $('dismiss').click();$('browse').click();
      for(const [s,targets] of registrations){
        $('lookup').value=s;$('lookup').dispatchEvent(new Event('input'));
        equal([...$('hits').querySelectorAll('[data-to]')].map(el=>el.dataset.to),targets,s,'exact search');
      }
      return {nodes:ids.length,arrows,symbols,icons,fallback,keys:registrations.size,fragments};
    },data);
    assert.deepEqual(errors,[]);
    console.log(file,JSON.stringify(stats));
  }finally{await p.close()}
}
(async()=>{
  const files=process.argv.slice(2);assert(files.length);
  const browser=await chromium.launch({headless:true,executablePath:process.env.SHELL_EXE||undefined});
  try{for(const f of files)await verify(browser,f)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
