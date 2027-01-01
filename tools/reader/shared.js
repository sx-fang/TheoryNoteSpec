// @begin ARROWS
function arrowShaft(v,to){
  const x=v.at(-2),y=v.at(-1);
  const dist=(a,b)=>Math.hypot(a-x,b-y);
  // Router-generated approaches may already end in a straight segment.
  // Keep its full bend intact, particularly after a tight U-turn.
  const [sx,sy,cx,cy,ex,ey]=v.slice(-8);
  // Leave room for the forward half of the head and the node outline.
  const length=dist(sx,sy),stop=5.5+(data[to].role==='Clause'?2.8:4.2);
  if(length>stop&&Math.abs(3*cx-2*sx-x)+Math.abs(3*cy-2*sy-y)+
      Math.abs(3*ex-sx-2*x)+Math.abs(3*ey-sy-2*y)<.001){
    const dx=(x-sx)*(1-stop/length)/3,dy=(y-sy)*(1-stop/length)/3;
    return [...v.slice(0,-6),sx+dx,sy+dy,sx+2*dx,sy+2*dy,sx+3*dx,sy+3*dy];
  }
  // Take the part of a cubic before its last intersection with a small
  // circle about the destination (de Casteljau subdivision).
  function prefix(radius){
    let i=v.length-8;
    while(i>0&&dist(v[i],v[i+1])<radius)i-=6;
    if(dist(v[i],v[i+1])<=radius)return [v[0],v[1]];
    const [a,b,c,d,e,f,g,h]=v.slice(i,i+8);
    let lo=0,hi=1;
    for(let j=0;j<14;j++){
      const t=(lo+hi)/2,s=1-t;
      const u=s*s*s*a+3*s*t*(s*c+t*e)+t*t*t*g;
      const w=s*s*s*b+3*s*t*(s*d+t*f)+t*t*t*h;
      if(dist(u,w)>radius)lo=t;else hi=t;
    }
    const t=(lo+hi)/2,s=1-t;
    const u=s*a+t*c,w=s*b+t*d,m=s*u+t*(s*c+t*e),n=s*w+t*(s*d+t*f);
    return [...v.slice(0,i+2),u,w,m,n,s*m+t*(s*s*c+2*s*t*e+t*t*g),s*n+t*(s*s*d+2*s*t*f+t*t*h)];
  }
  const approach=prefix(19),span=dist(...approach.slice(-2));
  if(span<stop+1)return v;
  let dx=(x-approach.at(-2))/span,dy=(y-approach.at(-1))/span;
  // A grazing line would bury one wing of the arrow in the card.
  // Bend the approach too, keeping the shaft and head on the same axis.
  const [left,top,width,height]=boxes[to];
  if(Math.abs(y-top)<1.1||Math.abs(y-top-height)<1.1){
    const sign=y<top+height/2?1:-1;
    if(sign*dy<.6){dy=.6*sign;dx=.8*Math.sign(dx||1)}
  }else{
    const sign=x<left+width/2?1:-1;
    if(sign*dx<.6){dx=.6*sign;dy=.8*Math.sign(dy||1)}
  }
  const out=prefix(47),a=out.at(-2),b=out.at(-1);
  const ux=a-(out.at(-4)??(2*a-v[2])),uy=b-(out.at(-3)??(2*b-v[3]));
  const join=Math.min(15,Math.max(stop+1,span*.8)),u=x-dx*join,w=y-dy*join;
  const h=Math.hypot(u-a,w-b)/3,ratio=h/(Math.hypot(ux,uy)||1);
  out.push(a+ratio*ux,b+ratio*uy,u-h*dx,w-h*dy,u,w);
  const step=(join-stop)/3;
  out.push(u+step*dx,w+step*dy,u+2*step*dx,w+2*step*dy,u+3*step*dx,w+3*step*dy);
  return out;
}
function cubic(v,to){
  const line=arrowShaft(v,to);
  return 'M'+line[0]+' '+line[1]+' C'+line.slice(2).join(' ');
}
// @end ARROWS

// @begin NAV
const ink={prem:'#128478',dep:'#697f97',def:'#7952bd',usage:'#a94c08'};
const linked=edges.filter(e=>e.kind!=='member');
const svg=$('wires');
svg.innerHTML='<defs>'+buttons(Object.entries(ink),([type,c])=>
  '<marker id="end-'+type+'" orient="auto" markerWidth="12" markerHeight="12" refX="5.5" refY="6" markerUnits="userSpaceOnUse"><polygon points="0,1 11,6 0,11" fill="'+c+'"/></marker>')+'</defs>'+
  buttons(linked,e=>{
    const d=curve(e);
    if(!d)throw Error('Missing statement link '+e.from+' / '+e.to);
    return '<g data-link="'+e.from+'/'+e.to+'"><path d="'+d+'" class="gap"/>'+
      '<path d="'+d+'" class="line" stroke="'+ink[e.kind]+'" '+(e.kind==='def'?'stroke-dasharray="7 5"':'')+
      ' marker-end="url(#end-'+e.kind+')"/></g>';
  })+'<g class="targets">'+buttons(linked,(e,i)=>'<path d="'+curve(e)+'" data-edge="'+i+'"><title>'+name(e.from)+' → '+name(e.to)+'</title></path>')+'</g>';
const paths=[...svg.querySelectorAll('g[data-link]')];
linked.forEach((e,i)=>{e.svg=paths[i]});
function reach(key,side,recursive=true){
  const visited=new Set([key]);
  const todo=[key];
  while(todo.length){
    const current=todo.pop();
    for(const next of side[current]){
      if(!visited.has(next)){visited.add(next);if(recursive)todo.push(next)}
    }
  }
  return visited;
}
function branch(key,deep){
  const nodes=key?reach(key,inputs,deep):new Set();
  const arrows=new Set(linked.filter(e=>nodes.has(e.from)&&nodes.has(e.to)&&(deep||e.to===key)));
  return {nodes,arrows,deep};
}
// Freeze the chosen depth per root. Union the actual edges, never infer
// extra links between the nodes of two different selections.
const pins=new Map(),pinnedNodes=new Set(),pinnedEdges=new Set();
function choices(id,value,change){
  const bar=$(id);
  function set(next){
    bar.dataset.value=next;
    for(const b of bar.children)b.setAttribute('aria-pressed',String(b.dataset.value===next));
  }
  bar.onclick=e=>{
    const next=e.target.closest('button')?.dataset.value;
    if(next&&next!==bar.dataset.value){set(next);change(next)}
    else if(id==='focusScope'&&next==='inputs'&&focused?.direct)expandInputs(base(inspected()));
  };
  set(value);return set;
}
choices('theme','dim',next=>document.documentElement.dataset.theme=next);
const directFocus=()=>$('focusScope').dataset.value==='inputs';
let directLinks=false,hideIndirect=false;
function pinControl(key){
  if(!key)setLayout('original');
  const inFocus=key&&$('focusScope').dataset.value!=='original';
  for(const btn of $('lineMode').children)btn.disabled=!!inFocus;
  $('lineMode').title=inFocus?'Overview links are available in Original layout':'Overview links';
  $('direct').disabled=!key;
  $('direct').checked=directFocus()?hideIndirect:directLinks;
  const b=$('pin'),locked=pins.has(key);
  b.disabled=!inputs[key]?.length;
  b.setAttribute('aria-pressed',String(locked));
  b.querySelector('span').textContent=locked?'Unpin':'Pin';
  b.setAttribute('aria-label',locked?'Unpin':'Pin');
  b.title=b.disabled?'No dependencies':locked?'Unpin dependencies':
    ($('direct').checked||directFocus())?'Pin direct dependencies':'Pin all upstream dependencies';
}
function refreshPins(){
  pinnedNodes.clear();pinnedEdges.clear();
  for(const {nodes,arrows} of pins.values()){
    for(const node of nodes)pinnedNodes.add(node);
    for(const edge of arrows)pinnedEdges.add(edge);
  }
  $('pins').hidden=!pins.size;
  $('pinList').innerHTML=buttons([...pins],([k,path])=>{
    const id=name(k),depth=path.deep?'All upstream dependencies':'Direct dependencies';
    return '<span class="pinChip"><button data-pin-root="'+k+'" title="'+id+' · '+depth+'">'+id+
      (path.deep?'':' · Direct')+'</button><button data-unpin="'+k+'" aria-label="Unpin '+id+'" title="Unpin '+id+'">×</button></span>';
  });
  const k=base(inspected());
  pinControl(k);illuminate(k,true);resize();
  if(k)bringIntoView(k);
}
function togglePin(k){
  if(!pins.delete(k))pins.set(k,branch(k,!$('direct').checked&&!directFocus()));
  refreshPins();
  $('pinList').scrollLeft=$('pinList').scrollWidth;
}
$('pin').onclick=()=>togglePin(base(inspected()));
$('clearPins').onclick=()=>{pins.clear();refreshPins()};
let highlighted,inspectingLine;
function illuminate(key,force=false,edge=null){
  if(key===highlighted&&edge===inspectingLine&&!force)return;
  highlighted=key;inspectingLine=edge;
  const mode=$('lineMode').dataset.value,selected=base(inspected());
  const directLayout=selected&&directFocus();
  const deep=selected?!$('direct').checked:mode!=='focus';
  const current=branch(key,deep);
  if(directLayout&&focused?.direct){
    current.nodes=new Set(deep?focused.upstream:focused.left);
    current.nodes.add(selected);
  }
  // In the overview, add only edges leaving the selection. Hover and pinned
  // premise sets retain their existing upstream semantics.
  const uses=new Set(!directLayout&&selected&&key===selected?outputs[selected]:[]);
  for(const child of uses)current.nodes.add(child);
  const focus=key||edge||(mode==='focus'&&pins.size);
  const match=k=>!focus||pinnedNodes.has(k)||(edge?(edge.from===k||edge.to===k):current.nodes.has(k));
  for(const [id,box] of Object.entries(nodeLabels)){
    const active=key===id;
    box.classList.toggle('dim',!match(id));
    box.classList.toggle('active',active);
    box.classList.toggle('directUse',uses.has(id));
    box.classList.toggle('onPath',!!focus&&!active&&match(id));
    box.classList.toggle('pinned',pins.has(id));
    (box.matches('button')?box:box.querySelector('button')).setAttribute('aria-pressed',String(id===selected));
  }
  for(const shell of $('nodes').querySelectorAll('[data-shell]')){
    const g=shell.dataset.shell;
    shell.classList.toggle('dim',!match(g)&&!data[g].needs.some(match));
    shell.classList.toggle('active',g===key);
  }
  for(const e of linked){
    const outgoing=e.from===selected&&uses.has(e.to);
    const hit=edge?e===edge:outgoing||current.arrows.has(e),locked=pinnedEdges.has(e);
    e.svg.classList.toggle('outgoing',outgoing);
    const overview=mode==='all'||(mode==='results'&&data[e.to].role==='Clause');
    e.svg.classList.toggle('quiet',!locked&&!hit&&!overview);
    e.svg.classList.toggle('backgroundLink',!!(key||edge)&&!locked&&!hit&&overview);
    e.targetPath.classList.toggle('unavailable',!overview||!!selected);
    e.svg.classList.toggle('traced',hit);
    e.svg.classList.toggle('pinnedWire',locked);
  }
  if(focused&&(focused.root===selected||directLayout&&focused.direct))refreshFocusLinks();
}

// Graph navigation. All coordinates are in the unscaled board's coordinate system.
let scale=1,tx=0,ty=0,vw=0,vh=0,viewX=0,viewY=0;
let extent=[0,0,W,H];
const clamp=(v,l,h)=>Math.max(l,Math.min(v,h));
// Layout coordinates are local to a graph. Align both layers at the clicked
// card, without changing the user's pan and zoom on the board itself.
let layoutX=0,layoutY=0;
function placeLayout(x=0,y=0){
  layoutX=x;layoutY=y;
  const offset=x||y?'translate('+x+'px,'+y+'px)':'';
  $('nodes').style.transform=svg.style.transform=offset;
}
function centerBounds([l,t,r,b]){
  tx=(vw-(l+r+2*layoutX)*scale)/2;
  ty=(vh-(t+b+2*layoutY)*scale)/2;
}
function applyView(constrain=true){
  const bound=(t,size,lo,hi)=>clamp(t,Math.min(size/3,60)-hi*scale,size-Math.min(size/3,60)-lo*scale);
  if(constrain&&!movingUnit?.active){
    tx=bound(tx,vw,extent[0]+layoutX,extent[2]+layoutX);
    ty=bound(ty,vh,extent[1]+layoutY,extent[3]+layoutY);
  }
  board.classList.toggle('compact',scale<.55);
  board.style.setProperty('--overviewSize',Math.max(36,12/scale)+'px');
  board.style.setProperty('--levelSize',clamp(11/scale,8,28)+'px');
  board.style.transform='translate('+tx+'px,'+ty+'px) scale('+scale+')';
  $('actual').textContent=Math.round(scale*100)+'%';
  $('zoomOut').disabled=scale<=minScale()+.00001;
  $('zoomIn').disabled=scale>=3.5;
}
const minScale=()=>Math.min(vw/(extent[2]-extent[0]),vh/(extent[3]-extent[1]));
function fit(){
  readViewport(true);
  if(!vw||!vh)return;
  scale=minScale();
  centerBounds(extent);
  applyView();
}
function magnify(value,x=vw/2,y=vh/2){
  const next=clamp(value,Math.min(minScale(),scale),Math.max(minScale(),3.5));
  tx=x-(x-tx)*next/scale;ty=y-(y-ty)*next/scale;
  scale=next;applyView();
}
// Keep board coordinates fixed on screen when the inspector, toolbar or
// pin strip takes up space. Fit is an explicit operation.
function readViewport(reframe=false){
  const r=view.getBoundingClientRect();
  tx+=viewX-r.x;ty+=viewY-r.y;
  vw=r.width;vh=r.height;viewX=r.x;viewY=r.y;
  // Fit to the unobstructed area, while still letting the map pan behind the controls.
  const dock=$('focusBar');
  if(reframe||dock.hidden)dock.style.translate='';
  if(!dock.hidden)vh=Math.max(1,Math.min(vh,dock.getBoundingClientRect().top-viewY-4));
}
function resize(){readViewport();applyView(false)}
function bringIntoView(k){
  const [x,y,w,h]=boxes[k];
  const reveal=(start,length,room)=>{
    if(length>room-16)return clamp(start,room-length-8,8)-start;
    return clamp(start,8,room-length-8)-start;
  };
  tx+=reveal(tx+(x+layoutX)*scale,w*scale,vw);
  ty+=reveal(ty+(y+layoutY)*scale,h*scale,vh);
  applyView();
}
new ResizeObserver(resize).observe(view);
$('fit').onclick=fit;
$('actual').onclick=()=>magnify(1);
$('zoomIn').onclick=()=>magnify(scale*1.28);
$('zoomOut').onclick=()=>magnify(scale/1.28);
const localPoint=e=>{const r=view.getBoundingClientRect();return [e.clientX-r.x,e.clientY-r.y]};
view.addEventListener('wheel',e=>{
  e.preventDefault();
  const delta=clamp(e.deltaY*(e.deltaMode?16:1),-150,150);
  magnify(scale*Math.exp(-delta*.002),...localPoint(e));
},{passive:false});
const fingers=new Map();
let dragging=false,disallowClick=false,originPoint;
const moveButton=$('moveNodes');
const defaultGestures=view.getAttribute('aria-description');
moveButton.onclick=()=>{
  cancelGesture();
  const enabled=view.classList.toggle('moveNodes');
  moveButton.setAttribute('aria-pressed',String(enabled));
  moveButton.title=enabled?'Lock node positions and pan from any card':'Enable dragging individual nodes';
  view.setAttribute('aria-description',enabled?
    'Click a node to expand its direct inputs. Click the last expanded node again to undo one level. Shift-click to view its source. Drag a node to move it or drag the background to pan.':defaultGestures);
};
function gesture(){
  const [a,b]=fingers.values();
  if(!b)return [...a,1];
  return [(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))];
}
view.addEventListener('pointerdown',e=>{
  const pan=e.button===1&&e.pointerType==='mouse';
  if(e.button!==0&&!pan)return;
  if(pan){e.preventDefault();view.setPointerCapture(e.pointerId)}
  if(!fingers.size){
    disallowClick=false;originPoint=localPoint(e);
    // Decide before a drag starts so a protected node never enters the
    // preview, auto-pan or route recalculation paths.
    prepareMove(!pan&&view.classList.contains('moveNodes')?e.target.closest('[data-box]')?.dataset.box:null);
  }else finishMove();
  fingers.set(e.pointerId,localPoint(e));
  if(fingers.size>1)disallowClick=true;
});
view.addEventListener('auxclick',e=>{if(e.button===1)e.preventDefault()});
view.addEventListener('pointermove',e=>{
  if(!fingers.has(e.pointerId))return;
  const prev=gesture(),p=localPoint(e);
  if(!dragging&&fingers.size===1&&Math.hypot(p[0]-originPoint[0],p[1]-originPoint[1])<5)return;
  if(!dragging){
    dragging=disallowClick=true;view.classList.add('moving');
    for(const id of fingers.keys())view.setPointerCapture(id);
  }
  fingers.set(e.pointerId,p);const now=gesture();
  if(movingUnit&&fingers.size===1){
    moveUnit((p[0]-originPoint[0])/scale,(p[1]-originPoint[1])/scale,p);
    return;
  }
  if(fingers.size>1)magnify(scale*now[2]/prev[2],prev[0],prev[1]);
  tx+=now[0]-prev[0];ty+=now[1]-prev[1];applyView();
});
function release(e){
  if(!fingers.has(e.pointerId))return;
  finishMove();
  fingers.delete(e.pointerId);
  if(!fingers.size){dragging=false;view.classList.remove('moving')}
}
// A window switch can swallow pointerup. Stop edge scrolling even when
// no further pointer event reaches this document.
function cancelGesture(){
  if(!fingers.size)return;
  const ids=[...fingers.keys()];
  fingers.clear();dragging=false;disallowClick=true;
  view.classList.remove('moving');
  for(const id of ids)if(view.hasPointerCapture(id))view.releasePointerCapture(id);
  finishMove(true);
}
window.addEventListener('pointerup',release);
window.addEventListener('pointercancel',e=>{if(fingers.has(e.pointerId))cancelGesture()});
view.addEventListener('lostpointercapture',e=>{
  if(e.target===view&&fingers.has(e.pointerId))cancelGesture();
});
window.addEventListener('blur',cancelGesture);
document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelGesture()});
view.addEventListener('click',e=>{
  if(disallowClick&&e.detail){e.stopPropagation();disallowClick=false}
},true);
view.addEventListener('keydown',e=>{
  const nudge={ArrowDown:[0,-70],ArrowUp:[0,70],ArrowLeft:[70,0],ArrowRight:[-70,0]}[e.key];
  if(nudge){e.preventDefault();tx+=nudge[0];ty+=nudge[1];applyView()}
  if(e.key==='+'||e.key==='=')magnify(scale*1.28);
  if(e.key==='-')magnify(scale/1.28);
  if(e.key==='0')fit();
});
view.addEventListener('focusin',e=>{
  const k=e.target.closest('[data-box]')?.dataset.box;
  if(k&&e.target.matches(':focus-visible'))bringIntoView(k);
});
// @end NAV

// @begin EVENTS
// A visible source panel is independent of the selection and its layout.
function setSource(open){
  $('inspector').hidden=!open;
  $('sourceToggle').setAttribute('aria-expanded',String(open));
}
function inspectNode(k){
  if(base(inspected())!==k)select(k,'','',true,{inspect:true});
  setSource(true);
}
// A newly visible or wider toolbar must not intercept the next click.
function keepClickClear(event,card){
  const dock=$('focusBar');
  if(!event.detail||dock.hidden)return;
  dock.style.translate='';
  const r=dock.getBoundingClientRect(),{clientX:x,clientY:y}=event;
  if(x<r.left||x>r.right||y<r.top||y>r.bottom)return;
  const gap=clamp(y-card.getBoundingClientRect().top+5,14,48);
  const lift=Math.min(r.top-viewY-4,Math.ceil(r.bottom-y+gap));
  if(lift>0)dock.style.translate='0 -'+lift+'px';
}
$('sourceToggle').onclick=()=>setSource($('inspector').hidden);
$('clearSelection').onclick=()=>clearSelection();
document.addEventListener('click',event=>{
  const b=event.target.closest('button');
  if(!b)return;
  const d=b.dataset;
  if(d.node){
    if(event.shiftKey){inspectNode(d.node);return}
    if(focused?.direct&&focused.levels.at(-1).key===d.node)undoLevel();
    else{
      const [x,y,w,h]=boxes[d.node];
      openLayout(d.node,'inputs',[x+w/2,y+h/2]);
    }
    keepClickClear(event,b);
  }
  else if(d.pinRoot)select(d.pinRoot,'','',true);
  else if(d.unpin){pins.delete(d.unpin);refreshPins()}
  else if(d.to){
    const fresh=!!b.closest('dialog,#board');
    if(b.closest('dialog')){$('finder').close();setSource(true)}
    select(d.to,d.glyph,d.context,fresh);
  }else if(d.depth!==undefined){previous.push({trail:[...trail],marked});trail=trail.slice(0,Number(d.depth)+1);marked='';show()}
  else if(b.id==='back'){
    if(focused?.direct&&focused.levels.length>1&&previous.at(-1)===focused.levels.at(-1).before){
      undoLevel();return;
    }
    if(previous.length)({trail,marked}=previous.pop());
    else{trail.pop();marked=''}
    show();
  }
  else if(b.id==='dismiss')setSource(false);
  else if(b.id==='browse')browse();
  else if(b.id==='close')$('finder').close();
  else if(b.id==='magnify')enlarge();
  else if(b.id==='sourcePage')openPage(data[base(inspected())].rect[0]);
  else if(b.id==='zoomClose')$('zoom').close();
});
document.addEventListener('keydown',e=>{
  if(e.defaultPrevented)return;
  if(document.querySelector('dialog[open]'))return;
  if(e.key==='Escape'){
    if($('noteInfo').matches(':popover-open'))return;
    if(fingers.size)cancelGesture();
    else if(!$('inspector').hidden)setSource(false);
    else clearSelection();
  }
  if(e.key==='/'){e.preventDefault();browse()}
});
$('lookup').addEventListener('input',search);
$('direct').onchange=()=>{
  if(directFocus())hideIndirect=$('direct').checked;
  else directLinks=$('direct').checked;
  pinControl(base(inspected()));illuminate(base(inspected()),true);
};
choices('lineMode','focus',()=>illuminate(base(inspected()),true));
view.addEventListener('pointerover',e=>{
  if(inspected()||dragging||e.pointerType!=='mouse')return;
  const id=e.target.closest('[data-edge]')?.dataset.edge;
  illuminate(e.target.closest('[data-box]')?.dataset.box||'',false,id===undefined?null:linked[Number(id)]);
});
view.addEventListener('pointerleave',()=>{if(!inspected())illuminate('')});

// Right-click opens the card itself. Keep the action menu off the card.
const quick=$('quickMenu');
function hideQuick(){quick.hidden=true;quick.replaceChildren()}
function openLayout(k,mode,anchor=null){
  if(mode==='inputs'&&focused?.direct){expandInputs(k,anchor);return}
  setLayout(mode);
  if(base(inspected())!==k)select(k,'','',true,{anchor,explicit:true});
  else switchFocus(anchor);
}
view.addEventListener('contextmenu',e=>{
  if(e.shiftKey||dragging)return;
  e.preventDefault();
  const k=e.target.closest('[data-box]')?.dataset.box;
  if(k){hideQuick();inspectNode(k);return}
  showQuick('',e.clientX,e.clientY,!e.button);
});
$('moreActions').onclick=e=>{
  const r=$('moreActions').getBoundingClientRect();
  showQuick(base(inspected()),r.left,r.top,!e.detail,true);
};
function showQuick(k,x,y,keyboard,above=false){
  const selected=base(inspected());
  hideQuick();
  const title=document.createElement('strong');
  title.textContent=k?name(k):'Graph';
  quick.append(title);
  function action(id,label,run){
    const b=document.createElement('button');b.textContent=label;b.dataset.action=id;
    b.onclick=()=>{hideQuick();run()};quick.append(b);
  }
  if(k){
    action('inputs','Direct inputs',()=>openLayout(k,'inputs'));
    if(focused?.direct)action('restart','Start here',()=>restartInputs(k));
    action('full','Full context',()=>openLayout(k,'full'));
    action('source','View source',()=>inspectNode(k));
    if(focused?.direct&&!$('levelBar').getClientRects().length){
      focused.levels.forEach(({key},i)=>action('level-'+i,'Level '+(i+1)+' · '+name(key),()=>visitLevel(i)));
    }
    if(inputs[k].length)action('pin',pins.has(k)?'Unpin':directFocus()||$('direct').checked?
      'Pin direct inputs':'Pin all dependencies',()=>togglePin(k));
    action('enlarge','Enlarge statement',()=>enlarge(k));
    action('page','Original page',()=>openPage(data[k].rects?.[0][0]??data[k].rect[0]));
  }else{
    action('find','Find in statements',browse);
    action('fit','Fit graph',fit);
    if(focused)action('center','Fit focus',()=>$('fitFocus').click());
    if(!$('fitUpstream').hidden)action('upstream','Fit upstream',()=>$('fitUpstream').click());
    if(!$('resetLayout').disabled)action('reset','Reset layout',()=>$('resetLayout').click());
  }
  if(focused?.direct&&focused.levels.length>1)action('undo','Undo level',undoLevel);
  if(focused)action('original','Original layout',()=>openLayout(selected,'original'));
  if(!$('back').disabled)action('back','Back',()=>$('back').click());
  if(selected)action('close','Clear selection',clearSelection);
  quick.hidden=false;
  quick.style.left=clamp(x,6,innerWidth-quick.offsetWidth-6)+'px';
  quick.style.top=clamp(above?y-quick.offsetHeight-6:y,6,innerHeight-quick.offsetHeight-6)+'px';
  if(keyboard)quick.querySelector('button').focus({preventScroll:true});
}
document.addEventListener('pointerdown',e=>{
  if(!quick.hidden&&!quick.contains(e.target))hideQuick();
},true);
document.addEventListener('keydown',e=>{
  if(quick.hidden)return;
  if(e.key==='Escape'){e.preventDefault();hideQuick();view.focus({preventScroll:true})}
  else if(e.key==='ArrowDown'||e.key==='ArrowUp'){
    e.preventDefault();e.stopPropagation();
    const list=[...quick.querySelectorAll('button')],i=list.indexOf(document.activeElement);
    list[(i+(e.key==='ArrowDown'?1:-1)+list.length)%list.length].focus();
  }
},true);
window.addEventListener('resize',hideQuick);
window.addEventListener('blur',hideQuick);
document.addEventListener('wheel',e=>{if(!quick.hidden&&!quick.contains(e.target))hideQuick()},{passive:true});
// @end EVENTS

// @begin DRAG
function setPosition(k,x,y){
  if(focused){positionFocus(k,x,y);return}
  const home=frames[k]||original[k],dx=x-home[0],dy=y-home[1];
  for(const key of members(k)){
    boxes[key][0]=original[key][0]+dx;
    boxes[key][1]=original[key][1]+dy;
    nodeLabels[key].style.transform='translate('+dx+'px,'+dy+'px)';
  }
  if(enclosures[k]){
    enclosures[k][0]=x;enclosures[k][1]=y;
    $('nodes').querySelector('[data-shell="'+k+'"]').style.transform='translate('+dx+'px,'+dy+'px)';
  }
}
function prepareMove(k){
  if(!k){movingUnit=null;return}
  const key=unit(k),[x,y,w,h]=frame(key);
  movingUnit={key,x,y,w,h,left:x,top:y,active:false,dx:0,dy:0,panX:0,panY:0,
    incident:linked.filter(e=>unit(e.from)===key||unit(e.to)===key)};
}
function paintMove(){
  redraw=0;
  if(!movingUnit)return;
  const m=movingUnit;
  // Pan only while an actual node drag is held near an edge.
  const speed=(v,size)=>clamp((33-v)/3,0,12)-clamp((v-size+33)/3,0,12);
  const sx=speed(m.pointer[0],vw),sy=speed(m.pointer[1],vh);
  if(sx||sy){
    tx+=sx;ty+=sy;m.panX-=sx/scale;m.panY-=sy/scale;applyView();
    redraw=requestAnimationFrame(paintMove);
  }
  updateDrop(m);
  setPosition(m.key,m.left,m.top);
  if(focused){previewFocusMove(m.key);return}
  for(const e of m.incident){
    const v=coordinates(e);
    const near=bridge(e,v,true);
    if(near&&needsTurn(v,near)){put(e,cubic(near,e.to));continue}
    if(distorted(v)){
      const [x,y]=v,u=v.at(-2),w=v.at(-1);
      put(e,cubic([x,y,x+(u-x)*.32,y+(w-y)*.22,u,w-(w-y)*.23,u,w],e.to));
    }else put(e,cubic(v,e.to));
  }
}
function decorateUnit(key,on){
  for(const k of members(key))nodeLabels[k].classList.toggle('beingMoved',on);
  $('nodes').querySelector('[data-shell="'+key+'"]')?.classList.toggle('beingMoved',on);
}
function updateDrop(m){
  m.left=Math.round(m.x+m.dx+m.panX);
  m.top=Math.round(m.y+m.dy+m.panY);
}
function moveUnit(dx,dy,pointer){
  const m=movingUnit;
  if(!m.active){
    m.active=true;decorateUnit(m.key,true);
    if(!focused)m.paths=m.incident.map(e=>e.svg.lastChild.getAttribute('d'));
    if(!inspected())illuminate('');
  }
  m.dx=dx;m.dy=dy;m.pointer=pointer;updateDrop(m);
  if(!redraw)redraw=requestAnimationFrame(paintMove);
}
function freePosition(m){
  const foreground=focused?.direct&&focused.left.has(m.key);
  const gap=18,others=(foreground?[...focused.left]:focused?Object.keys(boxes):units)
    .filter(k=>k!==m.key).map(frame);
  if(focused?.direct&&!foreground){
    const [l,t,r,b]=focused.indirect.has(m.key)?focused.bounds:focused.allBounds;
    others.push([l,t,r-l,b-t]);
  }
  const xs=[m.left,m.x],ys=[m.top,m.y];
  for(const [x,y,w,h] of others){
    xs.push(x+w+gap,x-m.w-gap);ys.push(y+h+gap,y-m.h-gap);
  }
  let best=[m.x,m.y],cost=Infinity;
  for(const x of xs)for(const y of ys){
    if(focused&&focused.split!==null&&(focused.left.has(m.key)?x+m.w>focused.split-gap:x<focused.split+gap))continue;
    const c=(x-m.left)**2+(y-m.top)**2;
    if(c>=cost)continue;
    if(others.some(([l,t,w,h])=>x+m.w+gap>l&&x<l+w+gap&&y+m.h+gap>t&&y<t+h+gap))continue;
    best=[x,y];cost=c;
  }
  return best;
}
// @end DRAG

// @begin COLLISION
function obstructed(v,obstacles=Object.values(boxes)){
  function intersects(l,t,r,b,x,y,a,c,d,e,u,w,depth){
    if(Math.max(x,a,d,u)<=l||Math.min(x,a,d,u)>=r||
       Math.max(y,c,e,w)<=t||Math.min(y,c,e,w)>=b)return false;
    if(depth>=12||(x>l&&x<r&&y>t&&y<b)||(u>l&&u<r&&w>t&&w<b))return true;
    const x1=(x+a)/2,y1=(y+c)/2,x2=(a+d)/2,y2=(c+e)/2,x3=(d+u)/2,y3=(e+w)/2;
    const x4=(x1+x2)/2,y4=(y1+y2)/2,x5=(x2+x3)/2,y5=(y2+y3)/2;
    const xx=(x4+x5)/2,yy=(y4+y5)/2;
    return intersects(l,t,r,b,x,y,x1,y1,x4,y4,xx,yy,depth+1)||
      intersects(l,t,r,b,xx,yy,x5,y5,x3,y3,u,w,depth+1);
  }
  for(const [l,t,w,h] of obstacles){
    const near=(x,y)=>x>=l-3&&x<=l+w+3&&y>=t-3&&y<=t+h+3;
    const pad=near(v[0],v[1])||near(v.at(-2),v.at(-1))?-.001:2;
    for(let i=0;i<v.length-2;i+=6)
      if(intersects(l-pad,t-pad,l+w+pad,t+h+pad,v[i],v[i+1],v[i+2],v[i+3],v[i+4],v[i+5],v[i+6],v[i+7],0))return true;
  }
  return false;
}
// Check both the full route and the visible shaft, including the
// straight approach to its arrow. Only run these tests after a drop.
function clearRoute(v,to,obstacles){return !obstructed(v,obstacles)&&!obstructed(arrowShaft(v,to),obstacles)}
// When faces overlap, connect across the gap. Avoid retaining a side
// port that points away from the destination after a card has moved.
function bridge(edge,v,preview=false,obstacles){
  const {from,to}=edge;
  if(unit(from)===unit(to))return;
  const a=frame(from),b=frame(to);
  for(const axis of [1,0]){
    const cross=1-axis,rank=axis+2,span=cross+2;
    const dir=Math.sign(b[axis]-a[axis]);
    const x=a[axis]+(dir>0?a[rank]:0),y=b[axis]+(dir<0?b[rank]:0);
    const gap=(y-x)*dir;
    if(gap<14||data[to].role==='Clause'&&(axis!==1||dir<0))continue;
    const lo=Math.max(a[cross],b[cross])+14,hi=Math.min(a[cross]+a[span],b[cross]+b[span])-14;
    if(hi<lo)continue;
    const last=v.at(cross-2);
    const port=data[to].role==='Clause';
    const end=port?last:Math.min(hi,Math.max(lo,last));
    const fraction=edge.focusPort??(outputs[from].indexOf(to)+1)/(outputs[from].length+1);
    const origin=a[cross]+a[span]*fraction;
    const start=Math.min(hi,Math.max(lo,.75*end+.25*origin));
    const point=(u,z)=>axis?[z,u]:[u,z];
    const c=gap*.4*dir;
    const path=[...point(x,start),...point(x+c,start),...point(y-c,end),
                ...point(y-(port?1:0),end)];
    if(preview||clearRoute(path,to,obstacles))return path;
  }
}
// @end COLLISION

// @begin ROUTER
function makeRouter(check=null,obstacles=Object.values(boxes)){
  const rects=obstacles.map(([x,y,w,h])=>[x-3,y-3,x+w+3,y+h+3]);
  const corners=rects.flatMap(([l,t,r,b])=>[[l-6,t-6],[r+6,t-6],[l-6,b+6],[r+6,b+6]])
    .filter(([x,y])=>!rects.some(([l,t,r,b])=>l<x&&x<r&&t<y&&y<b));
  function clear(a,b){
    for(const r of rects){
      let lo=0,hi=1;
      for(let j=0;j<2;j++){
        const v=b[j]-a[j];
        if(!v){if(a[j]<=r[j]||a[j]>=r[j+2])hi=-1;continue}
        const s=(r[j]-a[j])/v,t=(r[j+2]-a[j])/v;
        lo=Math.max(lo,Math.min(s,t));hi=Math.min(hi,Math.max(s,t));
        if(lo>=hi)break;
      }
      if(lo<hi)return false;
    }
    return true;
  }
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  const visible=new Map();
  function route(start,end){
    if(clear(start,end))return [start,end];
    const nodes=[...corners,start,end],n=nodes.length;
    const costs=Array(n).fill(Infinity),prev=[],visited=[];
    costs[n-2]=0;
    for(let z=0;z<n;z++){
      if(check&&z%32===0)check();
      let i=-1;
      for(let j=0;j<n;j++)if(!visited[j]&&(i<0||costs[j]<costs[i]))i=j;
      if(i===n-1||i<0||!Number.isFinite(costs[i]))break;
      visited[i]=true;
      for(let j=0;j<n;j++){
        if(visited[j])continue;
        const d=costs[i]+distance(nodes[i],nodes[j])+10;
        if(d>=costs[j])continue;
        const id=Math.max(i,j)*n+Math.min(i,j);
        let ok=visible.get(id);
        if(ok===undefined){
          ok=clear(nodes[i],nodes[j]);
          if(i<n-2&&j<n-2)visible.set(id,ok);
        }
        if(ok){costs[j]=d;prev[j]=i}
      }
    }
    if(!Number.isFinite(costs[n-1]))return [start,end];
    const line=[];
    for(let i=n-1;i!==undefined;i=prev[i])line.unshift(nodes[i]);
    return line;
  }
  // Prefer a single smooth turn. When a moved card blocks that curve, use
  // only as much corner rounding as the adjacent free space actually admits.
  function normal(k,[x,y]){
    const [l,t,w,h]=frame(k);
    const sides=[Math.abs(x-l),Math.abs(y-t),Math.abs(x-l-w),Math.abs(y-t-h)];
    return [[-1,0],[0,-1],[1,0],[0,1]][sides.indexOf(Math.min(...sides))];
  }
  const add=(a,v,t)=>[a[0]+t*v[0],a[1]+t*v[1]];
  const mix=(a,b,t)=>[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];
  function rounded(points,radius){
    const out=[...points[0]];
    let anchor=points[0];
    const lineTo=b=>{
      if(distance(anchor,b)>.01)out.push(...mix(anchor,b,1/3),...mix(anchor,b,2/3),...b);
      anchor=b;
    };
    for(let i=1;i<points.length-1;i++){
      const q=points[i];
      const trim=p=>mix(q,p,Math.min(.5,radius/Math.max(.01,distance(p,q))));
      const a=trim(points[i-1]),b=i===points.length-2
        ? mix(q,points[i+1],Math.max(0,Math.min(.5,radius/distance(q,points[i+1]),1-11/distance(q,points[i+1]))))
        : trim(points[i+1]);
      lineTo(a);
      out.push(...mix(a,q,2/3),...mix(b,q,2/3),...b);
      anchor=b;
    }
    lineTo(points.at(-1));
    return out;
  }
  function facing(k,other,slot){
    const [x,y,w,h]=frame(k),dx=(other[0]-x)/w-.5,dy=(other[1]-y)/h-.5;
    return Math.abs(dx)>Math.abs(dy)?[x+(dx>0?w:0),y+slot*h]:[x+w*slot,y+(dy>0?h:0)];
  }
  return (edge,p)=>{
    const {from,to}=edge;
    const link=bridge(edge,p,false,obstacles);
    if(link)return cubic(link,to);
    let a=p.slice(0,2),b=p.slice(-2);
    // Keep the association with the actual premise button, even if a
    // result is dragged above its sources. Other anchors can change sides.
    if(unit(from)!==unit(to)){
      const slot=(k,list)=>.19+.62*(list.indexOf(k)+1)/(list.length+1);
      const free=(k,p)=>{const q=add(p,normal(k,p),9);return clear(q,q)};
      const altA=facing(from,b,edge.focusPort??slot(to,outputs[from]));
      const backwards=(k,u,w)=>normal(k,u).reduce((sum,z,i)=>sum+z*(w[i]-u[i]),0)<0;
      if((backwards(from,a,b)||distance(altA,b)+65<distance(a,b))&&free(from,altA))a=altA;
      if(data[to].role!=='Clause'){
        const altB=facing(to,a,edge.focusEnd??slot(from,inputs[to]));
        if((backwards(to,b,a)||distance(altB,a)+45<distance(b,a))&&free(to,altB))b=altB;
      }
    }
    const na=normal(from,a),nb=normal(to,b),len=distance(a,b);
    for(const fraction of [.34,.14]){
      const handle=Math.min(155,Math.max(9,len*fraction));
      const arc=[...a,...add(a,na,handle),...add(b,nb,handle),...b];
      if(clearRoute(arc,to,obstacles))return cubic(arc,to);
    }
    const start=add(a,na,9),end=add(b,nb,14);
    const waypoints=route(start,end);
    // Lengthen the two end handles when there is space, avoiding tight
    // right angles just outside a node. Keep the final arrow tangent.
    for(const extra of [46,20,0]){
      const p0=add(start,na,extra),p1=add(end,nb,extra);
      if(extra&&(!clear(start,p0)||!clear(p1,end)))continue;
      const line=[a,p0,...waypoints.slice(1,-1),p1,b];
      for(const radius of [92,40,17,7,3]){
        const result=rounded(line,radius);
        if(clearRoute(result,to,obstacles))return cubic(result,to);
      }
    }
    return cubic(rounded([a,...waypoints,b],2),to);
  };
}
function needsTurn(v,near){
  const length=p=>Math.hypot(p[0]-p.at(-2),p[1]-p.at(-1));
  return length(v)>1.35*length(near)+15;
}
function distorted(v){
  const d=Math.hypot(v.at(-2)-v[0],v.at(-1)-v[1]);
  let len=0;
  for(let i=2;i<v.length;i+=2)len+=Math.hypot(v[i]-v[i-2],v[i+1]-v[i-1]);
  return len>1.82*d+95;
}
// @end ROUTER

// @begin EXTENT
function measureExtent(){
  extent=[0,0,W,H];
  for(const [x,y,w,h] of [...units.map(frame),...linked.map(e=>{
    const {x,y,width,height}=e.svg.lastChild.getBBox();return [x,y,width,height];
  })]){
    extent[0]=Math.min(extent[0],x-22);extent[1]=Math.min(extent[1],y-22);
    extent[2]=Math.max(extent[2],x+w+22);extent[3]=Math.max(extent[3],y+h+22);
  }
}
// @end EXTENT

// @begin RESET
function finishMove(cancelled=false){
  const m=movingUnit;
  if(redraw)cancelAnimationFrame(redraw);
  redraw=0;movingUnit=null;
  if(!m?.active)return;
  decorateUnit(m.key,false);
  if(cancelled){
    setPosition(m.key,m.x,m.y);
    // Restore the previewed paths directly. Re-routing would discard
    // earlier manual choices and incorrectly enable Reset layout.
    if(focused){
      for(const e of focused.drawn)if(e.from===m.key||e.to===m.key){
        for(const path of e.el.children)path.setAttribute('d',e.d);
      }
    }else m.incident.forEach((e,i)=>put(e,m.paths[i]));
    tx+=m.panX*scale;ty+=m.panY*scale;applyView();
    return;
  }
  setPosition(m.key,...freePosition(m));
  if(focused){settleFocus(false,m.key);return}
  settle();
}
$('resetLayout').onclick=()=>{
  if(focused){syncFocus(base(inspected()),{reset:true});return}
  for(const k of units){const [x,y]=frames[k]||original[k];setPosition(k,x,y)}
  settle();fit();
};
// @end RESET
