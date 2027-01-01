const $=id=>document.getElementById(id),board=$('board'),view=$('viewport');
const escapeHTML=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const buttons=(items,fn)=>items.map(fn).join(''),base=k=>k;
const name=k=>data[k].id,heading=k=>escapeHTML(data[k].title);
const keys=Object.keys(data),isDef=k=>data[k].role==='Define';
const edges=[],inputs=Object.create(null),outputs=Object.create(null);
const nodeLabels=Object.create(null),boxes=Object.create(null);
for(const key of keys){inputs[key]=data[key].needs;outputs[key]=[]}
for(const to of keys)for(const from of inputs[to]){
  const kind=isDef(from)?'def':data[to].refs?.includes(from)?'prem':'dep';
  edges.push({from,to,kind});outputs[from].push(to);
}
const fragments=new Map();
function fragment(page,spans){
  const id=page+'-'+spans.flat().join('-');
  if(!fragments.has(id)){
    const sheet=$('sheet'+page),root=sheet.querySelector(':scope > g'),clip=root.cloneNode(false);
    clip.id='clip-'+id;
    let index=0,range=0;
    for(const el of root.children){
      if(el.localName!=='g'){clip.append(el.cloneNode(true));continue}
      const part=el.cloneNode(false);
      for(const node of el.children){
        if(node.localName==='use'){
          const i=index++;
          if(range>=spans.length||i<spans[range][0])continue;
          if(i===spans[range][1])range++;
        }
        part.append(node.cloneNode(true));
      }
      if(part.childElementCount)clip.append(part);
    }
    if(range!==spans.length)throw Error('Incomplete PDF glyph run on page '+page);
    sheet.parentNode.append(clip);fragments.set(id,clip.id);
  }
  return '<use href="#'+fragments.get(id)+'"/>';
}
// One PDF coordinate frame per statement. A common heading and a specific
// clause can be on different pages. Neither gets its own centering or scale.
const printBlocks=new Map(),printScale=1.52;
function excerpt(k){
  const {x,w,h,pieces}=printBlocks.get(k);
  const body=buttons(pieces,({page,y,height,offset},i)=>
    '<svg class="excerptPage" y="'+offset+'" width="'+w+'" height="'+height+'" overflow="hidden" viewBox="'+
    [x,y,w,height].join(' ')+'" role="img" aria-label="'+name(k)+' · Page '+page+'">'+
    fragment(page,data[k].spans[i])+'</svg>');
  return '<svg class="printBlock" preserveAspectRatio="xMinYMin meet" style="width:'+(w*printScale)+'px" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>';
}
function icon(s,owner){
  const local=data[owner]?.outlines;
  if(local&&Object.hasOwn(local,s))return local[s];
  return Object.hasOwn(runs,s)?runs[s]:null;
}
function symbol(s,owner){
  const art=icon(s,owner);
  return art?'<svg class="mathRun" role="img" aria-label="'+escapeHTML(s)+'" viewBox="-1.4 -9 '+art[0]+' 12"><use href="#'+art[1]+'"/></svg>':'';
}
// Include the true outline extents of tall delimiters, primes and limits.
// A font's nominal text box can be several points smaller than its ink.
const glyphTables=new Map();
for(const row of Object.values(data)){
  await checkpoint("Reading statements");
  row.rects=row.rects.map(([page,x,y,w,h],piece)=>{
    if(!glyphTables.has(page))glyphTables.set(page,$('sheet'+page).querySelectorAll('use'));
    const table=glyphTables.get(page);
    let right=x+w,bottom=y+h;
    for(const [first,last] of row.spans[piece]){
      if(first<0||last>=table.length||first>last)throw Error('Missing glyphs on page '+page);
      for(let i=first;i<=last;i++){
        const b=table[i].getBBox();
        x=Math.min(x,b.x-1);y=Math.min(y,b.y-1);
        right=Math.max(right,b.x+b.width+1);bottom=Math.max(bottom,b.y+b.height+1);
      }
    }
    return [page,x,y,right-x,bottom-y];
  });
}
glyphTables.clear();
// Reuse the original separation after a shared prefix. A later part
// follows the same prefix without the intervening sibling statements.
const separations=new Map();
const prefixKey=(row,i)=>row.rects[i][0]+'|'+row.spans[i].flat().join(',');
for(const row of Object.values(data)){
  for(let i=1;i<row.rects.length;i++){
    const [page,,y,,h]=row.rects[i-1],[next,,top]=row.rects[i];
    if(next!==page)continue;
    const key=prefixKey(row,i-1);
    separations.set(key,Math.min(separations.get(key)??Infinity,Math.max(0,top-y-h)));
  }
}
for(const k of keys){
  const row=data[k],m=row.rects,x=Math.min(...m.map(r=>r[1]));
  // Allow for the opposite page margin even for an unnumbered display.
  const right=Math.max(...m.map(r=>r[1]+r[3]),row.role==='Clause'?595.276-x:0);
  let h=0;
  const pieces=m.map(([page,,y,,height],i)=>{
    if(i)h+=Math.min(12,separations.get(prefixKey(row,i-1))??5);
    const offset=h;h+=height;
    return {page,y,height,offset};
  });
  printBlocks.set(k,{x,w:right-x,h,pieces});
}
// Derive dimensions from the union of the original PDF windows, before
// computing ranks. A long node takes space without shrinking its neighbours.
const tiers=[],depth=Object.create(null),pending=new Map(),ready=[];
for(const k of keys){
  pending.set(k,inputs[k].length);depth[k]=0;
  if(!inputs[k].length)ready.push(k);
}
for(let i=0;i<ready.length;i++){
  const k=ready[i];
  for(const child of outputs[k]){
    depth[child]=Math.max(depth[child],depth[k]+1);
    pending.set(child,pending.get(child)-1);
    if(!pending.get(child))ready.push(child);
  }
}
if(ready.length!==keys.length)throw Error('The statement dependency graph contains a cycle.');
let area=0;
for(const k of keys){
  const block=printBlocks.get(k);
  const w=Math.ceil(Math.max(258,32+printScale*block.w));
  const h=Math.ceil(Math.max(68,32+printScale*block.h));
  boxes[k]=[0,0,w,h];area+=(w+68)*(h+105);
  (tiers[depth[k]]??=[]).push(k);
}
const xCenter=k=>boxes[k][0]+boxes[k][2]/2;
const widthFor=k=>boxes[k][2]+68;
const rowMax=Math.max(1280,Math.sqrt(area*2.5));
const rows=[];
let W=0,H=0;
for(const tier of tiers){
  if(!tier)continue;
  const mean=k=>inputs[k].reduce((s,key)=>s+xCenter(key),0)/Math.max(1,inputs[k].length);
  tier.sort((a,b)=>mean(a)-mean(b));
  let width=0;
  for(const k of tier){
    if(!width||width+widthFor(k)>rowMax){rows.push([]);width=0}
    rows.at(-1).push(k);boxes[k][0]=width;width+=widthFor(k);W=Math.max(W,width+80);
  }
}
for(const row of rows){
  const total=row.reduce((s,k)=>s+widthFor(k),0);
  let x=(W-total)/2+34;
  H+=82;
  for(const k of row){boxes[k][0]=Math.round(x);boxes[k][1]=H;x+=widthFor(k)}
  H+=Math.max(...row.map(k=>boxes[k][3]))+47;
}
H+=42;
board.classList.add('automatic');board.style.width=W+'px';board.style.height=H+'px';
$('nodes').innerHTML=buttons(keys,k=>{
  const [x,y,w,h]=boxes[k],r=data[k],kind=r.role==='Clause'?'resultCard':isDef(k)?'definition':'';
  return '<button data-box="'+k+'" data-node="'+k+'" class="box noteCard '+kind+'" style="left:'+x+'px;top:'+y+'px;width:'+w+'px;height:'+h+'px;--label-limit:'+Math.min(h*.55,w/(r.id.length*.68))+'px" aria-label="'+name(k)+' '+heading(k)+'"><span class="cardHead"><span class="label">'+name(k)+'</span></span><span class="pdfBlock">'+excerpt(k)+'</span></button>';
});
for(const el of $('nodes').children){
  const k=el.dataset.box,row=data[k];
  nodeLabels[k]=el;
  // Keep an entire declaration together, using only its own PDF glyphs.
  if(!row.marks.length)continue;
  const art=row.marks.map(s=>icon(s,k));
  if(!art.every(Boolean))continue;
  const em=1.4+row.id.length*.78+art.reduce((n,a)=>n+a[0]/10+.42,0);
  const limit=Math.min(boxes[k][3]*.52,(boxes[k][2]-16)/em);
  if(limit<28)continue;
  el.style.setProperty('--summaryLimit',limit+'px');
  const marks=document.createElement('span');marks.className='summaryMarks';
  marks.innerHTML=buttons(row.marks,s=>symbol(s,k));
  el.querySelector('.cardHead').append(marks);
}
const original=structuredClone(boxes),frames=Object.create(null),enclosures=Object.create(null),units=keys,unit=k=>k,members=k=>[k];
const frame=k=>boxes[k],shift=(k,i)=>boxes[k][i]-original[k][i];
let movingUnit=null,redraw=0,router;
function orderPorts(){
  const sources={},targets={};
  for(const k of keys){
    sources[k]=[...outputs[k]].sort((a,b)=>xCenter(a)-xCenter(b));
    targets[k]=[...inputs[k]].sort((a,b)=>xCenter(a)-xCenter(b));
  }
  for(const e of edges){
    e.depart=(sources[e.from].indexOf(e.to)+1)/(sources[e.from].length+1);
    e.arrive=(targets[e.to].indexOf(e.from)+1)/(targets[e.to].length+1);
  }
}
orderPorts();
function coordinates(e){
  const [x,y,w,h]=boxes[e.from],[l,t,r]=boxes[e.to];
  const a=x+12+(w-24)*e.depart,b=y+h,c=l+12+(r-24)*e.arrive,d=t-1;
  const u=Math.max(20,Math.min(225,(d-b)*.4));
  return [a,b,a,b+u,c,d-u,c,d];
}
/*ARROWS*/
/*COLLISION*/
/*ROUTER*/
function curve(e){
  if(e.path)return e.path;
  const v=coordinates(e);e.endpoints=v;
  if(v[7]>v[1]&&clearRoute(v,e.to))return e.path=cubic(v,e.to);
  router??=makeRouter(guard);
  return e.path=router(e,v);
}
for(const [i,e] of edges.entries()){
  curve(e);
  if(i%8===0)await checkpoint('Routing links '+(i+1)+' / '+edges.length);
}
router=null;
/*NAV*/
for(const [i,e] of linked.entries()){
  e.home=e.path;e.homePorts=e.endpoints;e.targetPath=svg.querySelector('[data-edge="'+i+'"]');
}
function put(e,d){
  for(const p of [e.svg.firstChild,e.svg.lastChild,e.targetPath])if(p.getAttribute('d')!==d)p.setAttribute('d',d);
}
/*DRAG*/
/*EXTENT*/
function settle(){
  taskStart=performance.now();guard();
  orderPorts();router=null;
  const moved=keys.some(k=>shift(k,0)||shift(k,1));
  for(const e of linked){
    if(!moved){e.path=e.home;e.endpoints=e.homePorts}
    else if(coordinates(e).some((x,i)=>e.endpoints[i]!==x)||
            obstructed(e.path.match(/-?[\d.]+(?:e[-+]?\d+)?/g).map(Number)))e.path=null;
    put(e,curve(e));guard();
  }
  router=null;
  if(moved)measureExtent();else extent=[0,0,W,H];
  $('resetLayout').disabled=!moved;applyView();
}
/*RESET*/
let trail=[],marked='',previous=[];
const inspected=()=>trail.at(-1)||'';
const leaf=k=>'<button class="leaf" data-to="'+k+'"><span>'+name(k)+'</span>'+heading(k)+'</button>';
function show(options){
  const k=inspected();$('focusBar').hidden=!k;
  if(!k)setSource(false);
  $('direct').disabled=!k;$('back').disabled=!previous.length&&trail.length<2;pinControl(k);
  if(k){
    const row=data[k],pages=[...new Set(row.rects.map(r=>r[0]))];
    const crumbs=buttons(trail,(key,i)=>(i?'›':'')+'<button data-depth="'+i+'">'+name(key)+'</button>');
    const list=(title,items)=>items.length?'<div class="sectionHead">'+title+'</div><div class="leaves">'+buttons(items,leaf)+'</div>':'';
    const symbols=buttons(Object.entries(row.symbols),([s,to])=>{
      const label=escapeHTML(s),icon=symbol(s,to);
      return '<button class="tag" data-to="'+to+'" data-glyph="'+label+'" title="'+(icon?'':'Source key · ')+label+' · '+name(to)+'">'+
        (icon||'<code class="sourceKey">'+label+'</code>')+'<span>'+name(to)+'</span></button>';
    });
    let html=(trail.length>1?'<div class="crumb">'+crumbs+'</div>':'')+
      '<div class="kicker"><span>'+row.id+'</span><div class="row"><button id="magnify" class="zoomBtn">Enlarge</button>'+
      buttons(pages,i=>'<button class="zoomBtn" data-page="'+i+'">Page '+i+'</button>')+
      '</div></div><div class="excerpt pdfBlock">'+excerpt(k)+'</div>';
    if(symbols)html+='<div class="sectionHead">Symbols</div><div class="tags">'+symbols+'</div>';
    if(row.refs){
      html+=list('(*) Premises',row.shared)+list(row.shared.length?row.id:'Premises',row.refs.filter(r=>!row.shared.includes(r)))+list('Definitions',inputs[k].filter(isDef));
    }else html+=list(row.role==='Group'?'Entries':'Direct dependencies',inputs[k]);
    if(row.discharged)html+=list('Discharged',row.discharged);
    if(row.localRefs)html+=list('Local references',row.localRefs);
    if(row.lawSource)html+=list('Probability space',[row.lawSource]);
    if(outputs[k].length)html+='<div class="sectionHead">Used by</div><div class="tags">'+buttons(outputs[k],t=>'<button class="tag" data-to="'+t+'">'+name(t)+'</button>')+'</div>';
    $('detail').innerHTML=html;$('inspector').scrollTop=$('detail').scrollTop=0;
  }else $('detail').replaceChildren();
  illuminate(k,true);syncFocus(k,options);
}
function select(k,glyph='',context='',fresh=false,options){
  if(trail.length)previous.push({trail:[...trail],marked});
  if(fresh)trail=[];
  trail=trail.includes(k)?trail.slice(0,trail.indexOf(k)+1):[...trail,k];marked=glyph;show(options);
}
function clearSelection(){trail=[];previous=[];marked='';show()}
function search(){
  const q=$('lookup').value.trim(),norm=s=>s.toLowerCase().replace(/[\\{}\s]/g,'');
  const exact=keys.filter(k=>data[k].marks.includes(q));
  const hits=exact.length?exact:keys.filter(k=>!q||[name(k),data[k].title,k,...data[k].marks].some(s=>q.length===1?s.includes(q):norm(s).includes(norm(q))));
  $('hits').innerHTML=buttons(hits,leaf)||'<p class="fine">No matches</p>';
}
function browse(){$('lookup').value='';search();$('finder').showModal();$('lookup').focus()}
function enlarge(k=inspected()){
  $('zoomTitle').textContent=name(k)+' · '+data[k].title;
  $('large').innerHTML='<div class="pdfBlock">'+excerpt(k)+'</div>';$('zoom').showModal();
}
let pageNo=1,pageScale=1;
function pageSize(q){
  pageScale=clamp(q,1,4);$('leafPage').firstElementChild.style.width=(100*pageScale)+'%';
  $('pageLess').disabled=pageScale<=1;$('pageMore').disabled=pageScale>=4;
}
function openPage(n){
  pageNo=clamp(n,1,pageCount);
  $('pageTitle').textContent='Page '+pageNo;
  $('prevPage').disabled=pageNo===1;$('nextPage').disabled=pageNo===pageCount;
  $('leafPage').innerHTML='<svg viewBox="0 0 595.276 841.89" role="img" aria-label="Original page '+pageNo+'"><use href="#sheet'+pageNo+'"/></svg>';
  if(!$('paper').open)$('paper').showModal();
  pageSize(1);$('leafPage').scrollTo(0,0);
}
$('prevPage').onclick=()=>openPage(pageNo-1);
$('nextPage').onclick=()=>openPage(pageNo+1);
$('pages').onclick=()=>openPage(1);
$('closePaper').onclick=()=>$('paper').close();
$('pageLess').onclick=()=>pageSize(pageScale/1.4);
$('pageMore').onclick=()=>pageSize(pageScale*1.4);
$('detail').addEventListener('click',event=>{if(event.target.dataset.page)openPage(+event.target.dataset.page)});
/*EVENTS*/
/*FOCUS*/
show();
