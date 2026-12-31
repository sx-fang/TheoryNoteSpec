// Admission before SVG inflation, with periodic checkpoints for browsers
// that expose a heap limit. No timer or polling remains active when idle.
const panel=document.getElementById('progress'),budgetInfo=/*BUDGET*/;
const MiB=1048576;
const stats=budgetInfo.nodes+' nodes · '+budgetInfo.links+' links';
let taskStart=performance.now(),lastYield=taskStart;
function reportFailure(e){
  const message=e?.message||String(e);
  if(document.documentElement.dataset.reader==='error')return;
  document.getElementById('artwork')?.remove();
  document.getElementById('sheets')?.replaceChildren();
  document.getElementById('workspace').hidden=true;
  document.getElementById('workspace').style.display='none';
  for(const el of document.querySelectorAll('dialog[open]'))el.close();
  for(const el of document.querySelectorAll('header button,header select,header input'))el.disabled=true;
  panel.hidden=false;panel.setAttribute('role','alert');
  panel.textContent='Unable to display the graph. '+stats+'. '+message+' The original PDF is available above.';
  document.documentElement.dataset.reader='error';
}
window.addEventListener('error',event=>reportFailure(event.error||event.message));
window.addEventListener('unhandledrejection',event=>reportFailure(event.reason));
function guard(){
  const {nodes,links,work,limits,bytes}=budgetInfo;
  const maxMemory=Math.min(1024*MiB,(navigator.deviceMemory||2)*256*MiB);
  const m=performance.memory;
  if(nodes>limits[0]||links>limits[1]||work>limits[2])throw Error('Graph complexity exceeds the configured limit.');
  if(bytes>maxMemory||m?.jsHeapSizeLimit>0&&m.jsHeapSizeLimit-m.usedJSHeapSize<bytes*1.35)
    throw Error('Insufficient browser memory budget. Estimated '+Math.ceil(bytes/MiB)+' MiB.');
  if(performance.now()-taskStart>15000)throw Error('The layout exceeded the 15-second time budget.');
}
async function checkpoint(label){
  guard();
  if(performance.now()-lastYield<36)return;
  panel.textContent=label+' · '+stats;
  await new Promise(resolve=>setTimeout(resolve,0));lastYield=performance.now();
}
async function startReader(){
  guard();
  const payload=document.getElementById('artwork');
  document.getElementById('sheets').innerHTML=payload.textContent;
  payload.remove();
  await checkpoint('Reading statements');
  /*READER*/
  guard();panel.hidden=true;
  // The progress line can wrap. Measure the graph only after it is gone.
  fit();
  document.getElementById('workspace').inert=false;
  document.documentElement.dataset.reader='ready';
}
startReader().catch(reportFailure);
