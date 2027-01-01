// A second view of the same data. The full layout, its paths and its
// camera are restored verbatim, including any earlier manual moves.
let focused=null;
const focusLinks=document.createElementNS('http://www.w3.org/2000/svg','g');
focusLinks.id='focusLinks';svg.append(focusLinks);
const divider=document.createElement('div');
divider.id='focusDivider';divider.hidden=true;board.prepend(divider);
const focusBox=k=>boxes[k];
function positionFocus(k,x,y){
  boxes[k][0]=x;boxes[k][1]=y;
  nodeLabels[k].style.transform='translate('+(x-original[k][0])+'px,'+(y-original[k][1])+'px)';
}
function focusBounds(rects,pad=32){
  let l=Infinity,t=Infinity,r=-Infinity,b=-Infinity;
  for(const [x,y,w,h] of rects){
    l=Math.min(l,x);t=Math.min(t,y);r=Math.max(r,x+w);b=Math.max(b,y+h);
  }
  return [l-pad,t-pad,r+pad,b+pad];
}
// A single generation of inputs has a common target. Reserve a central
// corridor so the upper cards need not route through the lower ones.
function directColumns(ids){
  const k=focused.root,src=ids.filter(t=>t!==k);
  if(src.length<3||src.length>24||nodeLabels[k].querySelector('.ports'))return false;
  const [, ,w]=boxes[k],gap=Math.min(w/2-18,58+src.length*13);
  const groups=[[],[]],height=[0,0];
  const spacing=src.length>12?26:42;
  for(const id of src){
    const j=height[0]<=height[1]?0:1;
    groups[j].push(id);height[j]+=boxes[id][3]+spacing;
  }
  const bottom=Math.max(...height)+50;
  positionFocus(k,-w/2,bottom);
  focused.rays=new Map();
  for(const [j,group] of groups.entries()){
    const sign=j?1:-1;
    let y=(Math.max(...height)-height[j])/2;
    for(const [i,id] of group.entries()){
      const [,,width,h]=boxes[id],x=sign*gap,mid=y+h/2;
      positionFocus(id,x-(j?0:width),y);
      const end=sign*gap*(i+.5)/group.length;
      const bend=Math.min((bottom-mid)*.35,Math.abs(x-end)*.92);
      focused.rays.set(id,[x,mid,x+(end-x)*.86,mid,end,mid+bend,end,bottom-1]);
      y+=h+spacing;
    }
  }
  return true;
}
// No other node participates in rank, row width, crossing reduction or
// port assignment. Input order is used only to break ties.
function focusPositions(left){
  const ids=Object.keys(data).filter(k=>left.has(k)),ranks=new Map(),levels=[];
  if(focused.direct&&directColumns(ids))return;
  // Only the initial placement treats the direct inputs as peers.
  // Links between them are routed together with the other upstream links.
  const parents=k=>focused.direct&&k!==focused.root?[]:inputs[k];
  const pending=new Map(ids.map(k=>[k,parents(k).length]));
  const queue=ids.filter(k=>!pending.get(k));
  for(let i=0;i<queue.length;i++){
    const k=queue[i],r=parents(k).reduce((a,p)=>Math.max(a,ranks.get(p)+1),0);
    ranks.set(k,r);(levels[r]??=[]).push(k);
    for(const child of outputs[k])if(left.has(child)&&(!focused.direct||child===focused.root)){
      pending.set(child,pending.get(child)-1);
      if(!pending.get(child))queue.push(child);
    }
  }
  if(queue.length!==ids.length)throw Error('Cycle in upstream dependencies.');
  const gx=48,gy=88,width=k=>boxes[k][2]+gx;
  const area=ids.reduce((s,k)=>s+width(k)*(boxes[k][3]+gy),0);
  const cap=focused.direct&&ids.length===3?ids.reduce((n,k)=>n+width(k),0):
    Math.max(Math.sqrt(1.65*area),...ids.map(width));
  const centers=new Map();
  function measure(level){
    let x=-level.reduce((a,k)=>a+width(k),0)/2;
    for(const k of level){centers.set(k,x+width(k)/2);x+=width(k)}
  }
  levels.forEach(measure);
  for(let pass=0;!focused.direct&&pass<4;pass++){
    const up=pass%2===0,side=up?outputs:inputs;
    for(const level of up?[...levels].reverse():levels){
      const bary=new Map();
      for(const k of level){
        const adj=side[k].filter(p=>left.has(p));
        bary.set(k,adj.length?adj.reduce((s,p)=>s+centers.get(p),0)/adj.length:centers.get(k));
      }
      level.sort((a,b)=>bary.get(a)-bary.get(b));measure(level);
    }
  }
  // A direct user may also depend on other statements, or on another
  // direct user. Neither adds a parent, a rank or an edge to this layer.
  const next=focused.direct?[]:[...new Set(outputs[focused.root])];
  if(next.length)levels.push(next);
  let y=0;
  for(const level of levels){
    const total=level.reduce((n,k)=>n+width(k),0);
    const maxWidth=level===next?Math.max(cap,...level.map(width),
      Math.sqrt(level.reduce((a,k)=>a+width(k)*(boxes[k][3]+gy),0)*1.65)):cap;
    const limit=Math.max(...level.map(width),total/Math.ceil(total/maxWidth));
    const lines=[];let row;
    for(const k of level){
      const w=width(k);
      if(!row||row.w+w>Math.min(maxWidth,limit+w*.48)){
        row={ids:[],w:0,h:0};lines.push(row);
      }
      row.ids.push(k);row.w+=w;row.h=Math.max(row.h,boxes[k][3]);
    }
    for(const row of lines){
      let x=(gx-row.w)/2;
      for(const k of row.ids){
        positionFocus(k,Math.round(x),Math.round(y+(row.h-boxes[k][3])/2));x+=width(k);
      }
      y+=row.h+gy;
    }
  }
}
// Attach a new branch outside the envelope of *all* earlier cards and
// curves. Only previously unclaimed nodes can be placed by this level.
function attachLevel(level,occupied){
  const {key,added}=level;
  const [l,t,r]=occupied;
  const anchored=!added.has(key);
  const [x,y,w,h]=boxes[key];
  // An indirect input or a peripheral label can be promoted to a new
  // branch. Keep its center and pack only its new inputs around it.
  const [cx,cy]=anchored?[x+w/2,y+h/2]:(level.anchor||[(l+r)/2,t-h/2-76]);
  const fresh=[...added].filter(id=>id!==key);
  const gap=42;
  // Compare the distances to the three available faces. Prefer open
  // space above a card unless its outer side is closer.
  const fanOut=focused.rays?.has(key)&&fresh.length>=3;
  const flank=anchored?data[key].role!=='Clause'&&(fanOut||Math.min(x-l,r-x-w)<y-t+24):cy>t;
  const side=flank?(cx<(l+r)/2?-1:1):0;
  level.side=side;
  if(!anchored)positionFocus(key,cx-w/2,cy-h/2);
  if(!fresh.length)return;
  const cross=id=>boxes[id][side?3:2],depth=id=>boxes[id][side?2:3];
  const breadth=fresh.reduce((s,id)=>s+cross(id)+gap,0);
  const area=fresh.reduce((s,id)=>s+(cross(id)+gap)*(depth(id)+96),0);
  const limit=Math.max(...fresh.map(cross),Math.sqrt(area*(side?1.3:2.6)),fresh.length<=(side?7:3)?breadth:0);
  const lines=[];
  for(const id of fresh){
    let row=lines.at(-1);
    if(!row||row.span+gap+cross(id)>limit){
      row={span:0,depth:0,ids:[]};lines.push(row);
    }
    row.span+=(row.ids.length?gap:0)+cross(id);
    row.depth=Math.max(row.depth,depth(id));
    row.ids.push(id);
  }
  let edge=side?(side<0?Math.min(l,cx-w/2)-100:Math.max(r,cx+w/2)+100):(anchored?t:boxes[key][1])-90;
  for(const row of lines){
    let q=(side?cy:cx)-row.span/2;
    for(const id of row.ids){
      if(side)positionFocus(id,Math.round(edge-(side<0?depth(id):0)),Math.round(q));
      else positionFocus(id,Math.round(q),Math.round(edge-depth(id)));
      q+=cross(id)+gap;
    }
    edge+=(side||-1)*(row.depth+96);
  }
}
function directLevel(key){
  return {key,members:new Set([key,...inputs[key]]),links:edges.filter(e=>e.to===key)
    .map(e=>({...e,source:e}))};
}
function collectLevels(){
  const f=focused;
  f.left=new Set();f.upstream=new Set();f.internal=[];
  for(const [i,level] of f.levels.entries()){
    level.added=new Set([...level.members].filter(id=>!f.left.has(id)));
    for(const id of level.members)f.left.add(id);
    f.upstream.add(level.key);
    for(const e of level.links)e.level=i;
    f.internal.push(...level.links);
    nodeLabels[level.key].dataset.level=String(i+1);
  }
  const roots=new Set(f.upstream);
  for(const id of f.upstream)for(const p of inputs[id])f.upstream.add(p);
  f.indirect=new Set([...f.upstream].filter(id=>!f.left.has(id)));
  f.others=Object.keys(data).filter(id=>!f.upstream.has(id));
  f.secondary=edges.filter(e=>f.upstream.has(e.to)&&!roots.has(e.to))
    .map(e=>({...e,source:e,secondary:true}));
  $('fitUpstream').hidden=!f.secondary.length;
  $('focusCount').textContent=f.levels.length===1?(f.left.size-1)+' direct · '+f.indirect.size+' indirect':
    f.levels.length+' levels · '+f.left.size+' nodes';
  $('levelBar').hidden=false;
  board.classList.toggle('nestedView',f.levels.length>1);
  $('undoLevel').hidden=f.levels.length===1;
  $('levelList').replaceChildren(...f.levels.map(({key},i)=>{
    const chip=document.createElement('button'),num=document.createElement('span');
    num.textContent=i+1;chip.append(num,name(key));chip.dataset.levelKey=key;
    chip.title='Fit '+name(key)+' and its direct inputs';
    chip.onclick=()=>visitLevel(i);
    return chip;
  }));
  $('levelList').scrollLeft=$('levelList').scrollWidth;
}
// A stage only sees its own predecessors as obstacles. Appending or
// undoing a stage reuses the earlier paths and any manual placements.
function layoutLevels(keep,moved){
  const f=focused,placed=new Set();
  let bounds;
  for(const [i,level] of f.levels.entries()){
    if(i>=keep&&!moved){
      if(!i){f.rays=null;focusPositions(level.members)}
      else attachLevel(level,bounds);
    }
    for(const id of level.members)placed.add(id);
    if(i>=keep){
      if(!i&&moved)f.rays=null;
      const obstacles=[...(moved?f.left:placed)].map(focusBox);
      if(i)protectCenter(obstacles);
      routeFocus(level.links,obstacles);
    }
    level.bounds=routedBounds(level.members,level.links);
    const [l,t,r,b]=level.bounds;
    bounds=bounds?[Math.min(l,bounds[0]),Math.min(t,bounds[1]),Math.max(r,bounds[2]),Math.max(b,bounds[3])]:level.bounds;
  }
  f.bounds=bounds;
}
function protectCenter(obstacles){
  if(!focused.rays)return;
  const rays=[...focused.rays.values()];
  const half=Math.abs(rays[0][0])-4,top=Math.min(...rays.map(v=>v[1]))-8;
  if(half>0)obstacles.push([-half,top,2*half,boxes[focused.root][1]-top+2]);
}
// In direct mode the primary cards and their paths are resolved first.
// Only their geometry and the viewport determine the reading scale.
function focusScale(){
  const [x,y,r,b]=focused.bounds;
  const margin=focused.direct?Math.min(100,Math.max(66,vh*.14),vh*.32):0;
  return Math.min(1.25,vw/(r-x),(vh-margin)/(b-y));
}
function restoreContext(){
  if(!focused?.direct)return;
  for(const level of focused.levels)delete nodeLabels[level.key].dataset.level;
  $('levelBar').hidden=true;$('levelList').replaceChildren();
  board.classList.remove('directView','nestedView');
  for(const id of focused.indirect)nodeLabels[id].classList.remove('indirectNode');
  for(const id of focused.others){
    const el=nodeLabels[id];
    boxes[id][2]=original[id][2];boxes[id][3]=original[id][3];
    el.classList.remove('contextNode','consumer');
    delete el.dataset.ref;
    for(const prop of ['--cw','--ch','--cf'])el.style.removeProperty(prop);
  }
}
// Rank the remaining upstream DAG backwards from its consumers. A direct
// input can itself feed another branch. It stays fixed even in that case.
function placeIndirect(){
  const {indirect,upstream,left,bounds:[l,t,r]}=focused;
  const pending=new Map(),ranks=new Map(),layers=[],queue=[];
  for(const id of indirect){
    nodeLabels[id].classList.add('indirectNode');
    const n=outputs[id].filter(k=>indirect.has(k)).length;
    pending.set(id,n);ranks.set(id,0);
    if(!n)queue.push(id);
  }
  for(const id of queue){
    const rank=ranks.get(id);
    (layers[rank]??=[]).push(id);
    for(const k of inputs[id])if(indirect.has(k)){
      ranks.set(k,Math.max(rank+1,ranks.get(k)));
      pending.set(k,pending.get(k)-1);
      if(!pending.get(k))queue.push(k);
    }
  }
  if(queue.length!==indirect.size)throw Error('Cycle in indirect dependencies.');
  // Anchor each sweep to the already placed direct cards. Never write to
  // their coordinates, sizes or connection ports in these passes.
  const center=new Map([...left].map(k=>[k,boxes[k][0]+boxes[k][2]/2]));
  const mid=(l+r)/2,gap=52;
  for(let pass=0;pass<5;pass++){
    const up=pass%2===0;
    for(const layer of up?layers:[...layers].reverse()){
      const scores=new Map();
      for(const k of layer){
        const near=(up?outputs:inputs)[k].filter(p=>upstream.has(p)&&center.has(p));
        scores.set(k,near.length?near.reduce((s,p)=>s+center.get(p),0)/near.length:center.get(k));
      }
      layer.sort((a,b)=>scores.get(a)-scores.get(b));
      let x=mid-layer.reduce((s,k)=>s+boxes[k][2]+gap,0)/2+gap/2;
      for(const k of layer){
        center.set(k,x+boxes[k][2]/2);x+=boxes[k][2]+gap;
      }
      // Translate small layers toward their consumers without allowing
      // long chains to drift away from the graph.
      const shift=layer.reduce((s,k)=>s+scores.get(k)-center.get(k),0)/layer.length;
      for(const k of layer)center.set(k,center.get(k)+clamp(shift,(l-r)/2,(r-l)/2));
    }
  }
  let bottom=t-64;
  for(const layer of layers){
    const height=Math.max(...layer.map(k=>boxes[k][3]));
    for(const k of layer){
      const [,,w,h]=boxes[k];
      positionFocus(k,Math.round(center.get(k)-w/2),Math.round(bottom-(height+h)/2));
    }
    bottom-=height+92;
  }
}
function arrangeContext(){
  const {others,bounds:[x,y,r,b]}=focused;
  board.classList.add('directView');
  focused.viewport=[vw,vh];
  focused.split=null;
  if(!others.length)return;
  // A click keeps the reader's zoom. Use that scale for peripheral labels
  // until an explicit fit requests a new frame.
  const fit=Math.max(.01,focused.contextScale||focusScale()),center=(x+r)/2;
  const gap=Math.ceil(6/fit),h=Math.ceil(23/fit),font=12/fit;
  const limit=Math.max((vw-28)/fit,r-x-32);
  const ctx=document.createElement('canvas').getContext('2d');
  if(ctx)ctx.font='600 12px "Segoe UI", sans-serif';
  const below=[],rest=[],uses=new Set(focused.levels.flatMap(level=>outputs[level.key]));
  for(const id of others){
    const el=nodeLabels[id],text=data[id].id;
    const w=Math.ceil(Math.max(40,(ctx?ctx.measureText(text).width:12*text.length)+16)/fit);
    boxes[id][2]=w;boxes[id][3]=h;
    el.style.setProperty('--cw',w+'px');el.style.setProperty('--ch',h+'px');
    el.style.setProperty('--cf',font+'px');el.dataset.ref=text;
    el.classList.add('contextNode');
    el.classList.toggle('consumer',uses.has(id));
    (uses.has(id)?below:rest).push(id);
  }
  // Only entries outside the upstream closure become peripheral labels.
  const rows=[];
  for(const id of [...below,...rest]){
    const w=boxes[id][2];
    let row=rows.at(-1);
    if(!row||row.width+gap+w>limit){
      row={width:0,ids:[]};rows.push(row);
    }
    row.width+=w+(row.ids.length?gap:0);row.ids.push(id);
  }
  const space=focused.contextScale?0:(vh/fit-(b-y))/2;
  const step=h+gap,room=Math.max(1,Math.floor((space-gap)/step));
  const inset=Math.max(0,space-Math.min(room,rows.length)*step-gap);
  // Leave room for a label to grow into its full card at the same center.
  let top=-Infinity;
  for(const [i,row] of rows.entries()){
    const d=inset+i*step+(i>=room?Math.max(0,space-inset-room*step)+gap:0);
    const clearance=Math.max(0,...row.ids.map(id=>(original[id][3]-h)/2));
    top=Math.ceil(Math.max(top+step,Math.max(b,focused.allBounds[3])+Math.max(d,clearance)));
    let left=Math.round(center-row.width/2);
    for(const id of row.ids){
      positionFocus(id,left,top);left+=boxes[id][2]+gap;
    }
  }
}
// Keep all other nodes reachable in reading order, beyond the actual
// bounds of both the focused cards and the curves between them.
function parkOthers(){
  const {others,bounds}=focused;
  if(!others.length){focused.split=null;divider.hidden=true;return}
  const gap=Math.max(155,(bounds[2]-bounds[0])*.12);
  const start=bounds[2]+gap;
  focused.split=start-gap/2;
  const area=others.reduce((a,k)=>a+(boxes[k][2]+44)*(boxes[k][3]+62),0);
  const limit=Math.max(Math.sqrt(area*1.38),...others.map(k=>boxes[k][2]));
  let x=0,y=0,h=0;
  for(const k of others){
    const [,,w,t]=boxes[k];
    if(x&&x+w>limit){x=0;y+=h+62;h=0}
    positionFocus(k,Math.round(start+x),y);h=Math.max(h,t);x+=w+44;
  }
}
function focusPorts(list){
  const center=k=>boxes[k][0]+boxes[k][2]/2;
  const src=new Map(),dst=new Map();
  for(const e of list){
    if(!src.has(e.from))src.set(e.from,[]);
    if(!dst.has(e.to))dst.set(e.to,[]);
    src.get(e.from).push(e);dst.get(e.to).push(e);
  }
  for(const row of src.values()){
    row.sort((a,b)=>center(a.to)-center(b.to));
    row.forEach((e,i)=>e.focusPort=(i+1)/(row.length+1));
  }
  for(const [k,row] of dst){
    row.sort((a,b)=>center(a.from)-center(b.from));
    const tags=nodeLabels[k].querySelector('.ports');
    row.forEach((e,i)=>{
      e.focusEnd=(i+1)/(row.length+1);
      if(tags){
        const tag=[...tags.children].find(t=>t.dataset.to===e.from);
        if(tag){
          if(row.length===tags.children.length)tag.style.order=i;
          e.tagOffset=(Number(tag.style.order)-(tags.children.length-1)/2)*59;
        }
      }
    });
  }
}
function focusCurve(e){
  const [x,y,w,h]=boxes[e.from],[l,t,r,height]=boxes[e.to];
  const a=x+12+(w-24)*e.focusPort,b=y+h;
  const c=l+(e.tagOffset===undefined?12+(r-24)*e.focusEnd:r/2+e.tagOffset);
  const u=Math.max(16,Math.min(195,(t-b)*.39));
  const side=e.level&&focused.levels[e.level].side;
  if(side&&side*(x+w/2-l-r/2)>0){
    const sx=side<0?x+w:x,ex=side<0?l:l+r;
    const sy=y+h/2,ey=t+12+(height-24)*e.focusEnd;
    const bend=side*Math.max(16,Math.min(190,Math.abs(ex-sx)*.42));
    return [sx,sy,sx-bend,sy,ex+bend,ey,ex,ey];
  }
  if(e.secondary&&focused.rays){
    const start=focused.rays.has(e.from),end=focused.rays.has(e.to);
    const side=(x,w)=>x+w/2<0?[x,x-54]:[x+w,x+w+54];
    const [sx,hx]=side(x,w),[ex,kx]=side(l,r);
    const sy=y+h*e.focusPort,ey=t+height*e.focusEnd;
    return [...(start?[sx,sy,hx,sy]:[a,b,a,b+u]),...(end?[kx,ey,ex,ey]:[c,t-1-u,c,t-1])];
  }
  return [a,b,a,b+u,c,t-1-u,c,t-1];
}
function routeFocus(list,obstacles){
  focusPorts(list);
  if(list[0]?.level&&focused.levels[list[0].level].side){
    const mid=id=>boxes[id][1]+boxes[id][3]/2;
    [...list].sort((a,b)=>mid(a.from)-mid(b.from))
      .forEach((e,i)=>e.focusEnd=(i+1)/(list.length+1));
  }
  let router;
  for(const e of list){
    if(typeof guard==='function')guard();
    const ray=e.to===focused.root&&focused.rays?.get(e.from);
    const v=ray||focusCurve(e);
    if((v[7]>v[1]||e.secondary||e.level)&&clearRoute(v,e.to,obstacles))e.d=cubic(v,e.to);
    else{
      router??=makeRouter(typeof guard==='function'?guard:null,obstacles);
      e.d=router(e,v);
    }
  }
}
function previewFocusMove(k){
  for(const e of focused.drawn)if(e.from===k||e.to===k){
    const d=cubic(focusCurve(e),e.to);
    for(const path of e.el.children)path.setAttribute('d',d);
  }
}
function focusLocked(e){
  if(e.kind!=='member')return pinnedEdges.has(e.source);
  return [...pins.values()].some(p=>p.nodes.has(e.from)&&p.nodes.has(e.to));
}
function refreshFocusLinks(){
  if(typeof guard==='function')taskStart=performance.now();
  const {root,upstream,internal,secondary}=focused;
  const included=new Set([...internal,...secondary].map(e=>e.source));
  const extras=edges.filter(e=>!included.has(e)&&focusLocked({...e,source:e})).map(e=>({...e,source:e}));
  if(extras.length)routeFocus(extras,Object.values(boxes));
  // The direct paths sit above the lighter upstream paths at crossings.
  const front=focused.direct?[...focused.levels].reverse().flatMap(level=>level.links):internal;
  focused.drawn=[...extras,...secondary,...front];
  focusLinks.innerHTML=buttons(focused.drawn,e=>{
    const outgoing=!focused.direct&&e.from===root;
    const kind=outgoing?'usage':e.kind==='member'?'dep':e.kind;
    const hit=included.has(e.source)&&(outgoing||upstream.has(e.to)&&(!$('direct').checked||
      (focused.direct?e.level!==undefined:e.to===root)));
    const locked=focusLocked(e);
    return '<g data-focus-link="'+e.from+'/'+e.to+'" class="'+(e.secondary?'secondaryLink ':'')+(outgoing?'outgoing ':'')+(hit?'traced ':'')+(locked?'pinnedWire':hit?'':'quiet')+
      '"><path class="gap" d="'+e.d+'"/><path class="line" stroke="'+ink[kind]+'" d="'+e.d+'" '+
      (kind==='def'?'stroke-dasharray="7 5"':'')+' marker-end="url(#end-'+kind+')"/></g>';
  });
  focused.drawn.forEach((e,i)=>e.el=focusLinks.children[i]);
  const box=focusLinks.getBBox();
  extent=focusBounds([...Object.values(boxes),[box.x,box.y,box.width,box.height]]);
  divider.hidden=focused.split===null;
  if(!divider.hidden){
    divider.style.left=focused.split+'px';divider.style.top=extent[1]+'px';
    divider.style.height=(extent[3]-extent[1])+'px';
  }
}
function routedBounds(ids,links){
  // Include the control hulls so no peripheral label covers a curve.
  const hull=[...ids].map(focusBox);
  for(const e of links){
    const v=e.d.match(/-?[\d.]+(?:e[-+]?\d+)?/g).map(Number);
    for(let i=0;i<v.length;i+=2)hull.push([v[i],v[i+1],0,0]);
  }
  return focusBounds(hull);
}
function settleFocus(initial=false,moved=null,keep=0){
  if(typeof guard==='function'){taskStart=performance.now();guard()}
  const {left,internal,direct,upstream,secondary}=focused;
  const primaryMove=!moved||left.has(moved);
  if(primaryMove){
    if(direct){
      if(moved)keep=focused.levels.findIndex(level=>level.members.has(moved));
      layoutLevels(keep,moved);
      placeIndirect();
    }else{
      routeFocus(internal,[...left].map(focusBox));
      focused.bounds=routedBounds(left,internal);
      if(initial)parkOthers();
    }
  }
  if(direct&&(primaryMove||upstream.has(moved))){
    const obstacles=[...upstream].map(focusBox);
    protectCenter(obstacles);
    routeFocus(secondary,obstacles);
    focused.allBounds=routedBounds(upstream,[...internal,...secondary]);
    arrangeContext();
  }
  refreshFocusLinks();
  if(!keep||moved)$('resetLayout').disabled=initial;
  if(!initial)applyView();
}
function centerFocus(fitGroup){
  if(focused.direct&&fitGroup&&(focused.contextScale||focused.viewport[0]!==vw||focused.viewport[1]!==vh)){
    focused.contextScale=null;
    arrangeContext();refreshFocusLinks();
  }
  if(fitGroup&&vw&&vh)scale=focusScale();
  centerBounds(focused.bounds);
  bringIntoView(focused.root);
  // A tall subgraph can leave a wide empty margin. Keep the other cards
  // beyond the viewport as well as the graph, without moving the focus.
  if(!focused.direct&&focused.others.length&&scale>0){
    const first=Math.min(...focused.others.map(k=>boxes[k][0]));
    const dx=Math.ceil((vw+24-tx)/scale-first);
    if(dx>0){
      for(const k of focused.others)positionFocus(k,boxes[k][0]+dx,boxes[k][1]);
      focused.split+=dx;refreshFocusLinks();applyView();
    }
  }
}
function syncFocus(k,{reset=false,explicit=false,restart=false,anchor=null,inspect=false}={}){
  readViewport();
  if(inspect){
    if(focused?.direct)markLevel(k);
    applyView(false);return;
  }
  if(!k||$('focusScope').dataset.value==='original'){
    if(focused){
      const saved=focused.saved;
      restoreContext();
      for(const [id,[x,y,transform]] of saved.positions){
        boxes[id][0]=x;boxes[id][1]=y;nodeLabels[id].style.transform=transform;
      }
      for(const [tag,order] of saved.ports)tag.style.order=order;
      placeLayout();focused=null;focusLinks.replaceChildren();divider.hidden=true;board.classList.remove('reflow');
      $('fitFocus').hidden=$('fitUpstream').hidden=true;$('focusCount').textContent='';
      $('resetLayout').disabled=saved.disabled;extent=saved.extent;
      scale=saved.scale;tx=saved.x-viewX;ty=saved.y-viewY;
      applyView();return;
    }
    applyView();if(k)bringIntoView(k);return;
  }
  const direct=directFocus();
  if(direct&&focused?.direct&&!restart){
    if(reset){settleFocus(true);centerFocus(true)}
    markLevel(k);
    if(anchor)applyView(false);
    else bringIntoView(k);
    return;
  }
  if(focused?.root===k&&focused.direct===direct&&!reset&&!restart){bringIntoView(k);return}
  restoreContext();
  const saved=focused?.saved||{positions:Object.keys(boxes).map(id=>[id,[boxes[id][0],boxes[id][1],nodeLabels[id].style.transform]]),
    ports:[...board.querySelectorAll('.ports button')].map(tag=>[tag,tag.style.order]),
    scale,x:tx+viewX,y:ty+viewY,extent,disabled:$('resetLayout').disabled};
  focused={root:k,saved,drawn:[],direct,contextScale:anchor?scale:null};
  board.classList.add('reflow');$('fitFocus').hidden=false;
  if(direct){
    focused.levels=[directLevel(k)];
    collectLevels();markLevel(k);
  }else{
    const upstream=reach(k,inputs),left=new Set([...upstream,...outputs[k]]);
    const others=Object.keys(data).filter(id=>!left.has(id));
    const internal=edges.filter(e=>upstream.has(e.to)||e.from===k).map(e=>({...e,source:e}));
    Object.assign(focused,{left,upstream,others,internal,secondary:[]});
    $('fitUpstream').hidden=true;
    $('focusCount').textContent=left.size+' of '+Object.keys(data).length;
    focusPositions(upstream);
  }
  $('fitFocus').title=direct?'Fit all expanded nodes and their direct inputs':'Fit the selection, its dependencies and its direct uses';
  settleFocus(true);
  if(anchor){
    const [x,y,w,h]=boxes[k];
    placeLayout(anchor[0]-x-w/2,anchor[1]-y-h/2);
    applyView(false);
  }else{
    placeLayout();centerFocus(explicit||reset);
  }
}
function markLevel(k){
  for(const btn of $('levelList').children)btn.setAttribute('aria-current',String(btn.dataset.levelKey===k));
}
function frameBounds([l,t,r,b]){
  readViewport(true);
  scale=Math.min(1.25,vw/(r-l),vh/(b-t));
  centerBounds([l,t,r,b]);
  applyView();
}
function visitLevel(i){
  const level=focused.levels[i];
  if(base(inspected())!==level.key)select(level.key,'','',true);
  frameBounds(level.bounds);
}
function expandInputs(k,anchor=null){
  const f=focused;
  const found=f.levels.findIndex(level=>level.key===k);
  if(found>=0){
    if(!anchor)visitLevel(found);
    else if(base(inspected())!==k)select(k,'','',true,{anchor});
    return;
  }
  readViewport();
  const level=directLevel(k);
  level.anchor=anchor;
  level.before={trail:[...trail],marked};
  level.camera={scale,x:tx+viewX,y:ty+viewY,contextScale:f.contextScale};
  f.contextScale=anchor?scale:null;
  previous.push(level.before);
  restoreContext();
  f.levels.push(level);
  collectLevels();settleFocus(true,null,f.levels.length-1);
  trail=[k];marked='';show({anchor});
  if(!anchor)centerFocus(true);
}
function undoLevel(){
  if(!focused?.direct)return;
  if(focused.levels.length===1)return clearSelection();
  const f=focused;
  restoreContext();
  const {before,camera}=f.levels.pop();
  f.contextScale=camera.contextScale;
  const i=previous.lastIndexOf(before);
  if(i>=0)previous.length=i;
  collectLevels();settleFocus(true,null,f.levels.length);
  trail=before.trail;marked=before.marked;show();
  scale=camera.scale;tx=camera.x-viewX;ty=camera.y-viewY;applyView();
}
function restartInputs(k){
  syncFocus(k,{explicit:true,restart:true});
  if(k!==base(inspected()))select(k,'','',true);
  else illuminate(k,true);
}
$('undoLevel').onclick=undoLevel;
function switchFocus(anchor=null){
  const k=base(inspected());
  pinControl(k);
  syncFocus(k,{explicit:true,anchor});
  illuminate(k,true);
}
const setLayout=choices('focusScope','original',()=>switchFocus());
$('fitFocus').onclick=()=>{if(focused){readViewport(true);centerFocus(true)}};
$('fitUpstream').onclick=()=>{
  if(!focused?.direct)return;
  frameBounds(focused.allBounds);
};
