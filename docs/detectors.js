// Show stored Python fits. No model is fitted in the browser.
(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const params=new URLSearchParams(location.search);
  const {sources,settings,orders}=DETECTORS;
  const keys=Object.keys(orders).sort((a,b)=>{
    const rank=s=>s.startsWith("seed-")?10000+Number(s.slice(5)):Number(s);
    return rank(a)-rank(b);
  });
  const translations=[...document.querySelectorAll('[data-es]')].map(el=>[el,el.textContent]);
  let es=params.get('lang')==='es';
  let source=params.get('source')==='waterloo'?'waterloo':'illinois';
  let key=keys.includes(params.get('order'))?params.get('order'):'0231';
  let pair=settings.includes(params.get('axes'))?params.get('axes'):'ZZ';
  let duplicate=params.get('mode')==='duplicate', swapped=params.get('swap')==='1';
  const tr=(en,spa)=>es?spa:en;
  const num=x=>x.toLocaleString(es?'es-EC':'en-US');
  const value=x=>x===0?'0':(x<1e-4?x.toExponential(3):x.toFixed(6)).replace('.',tr('.',','));
  const selected=()=>orders[key].map(i=>sources[source].fixture.data[i]);

  function layout(){
    document.documentElement.lang=es?'es':'en';
    document.title=tr('Detector order','Orden de los detectores')+' · Six-State Boundary';
    translations.forEach(([el,en])=>el.textContent=es?el.dataset.es:en);
    $('lang').textContent=es?'EN':'ES';
    $('lang').setAttribute('aria-label',es?'English':'Español');
    $('threshold').textContent=tr('0.0001','0,0001');
    $('dataset').value=source;
    $('permutation').replaceChildren();
    const within=document.createElement("optgroup"), shuffled=document.createElement("optgroup");
    within.label=tr('Within each setting','En cada ajuste');
    shuffled.label=tr('Full file','Archivo completo');
    for(const order of keys){
      if(order.startsWith('seed-')){
        shuffled.append(new Option(tr('Shuffle ','Mezcla ')+order.slice(5),order));
      }else{
        const digits=Array.from(order,c=>Number(c)+1).join(' · ');
        within.append(new Option(digits,order));
      }
    }
    $('permutation').append(within,shuffled);
    $('setting').replaceChildren(...settings.map(s=>new Option(s,s)));
    draw();
  }

  function example(){
    // Start with the canonical file. Only one of its nine settings is changed.
    const original=sources[source].fixture, start=settings.indexOf(pair)*4;
    const rows=original.data.slice();
    rows[start+1]={...rows[start+1],detectors_used:rows[start].detectors_used.slice()};
    if(swapped)[rows[start],rows[start+1]]=[rows[start+1],rows[start]];
    return {...original,data:rows};
  }

  const filename=()=>source+'-'+pair+'-duplicate-'+Number(swapped)+'.json';
  function drawDuplicate(start){
    const original=sources[source].fixture.data.slice(start,start+4);
    const input=example().data.slice(start,start+4);
    const sorted=input.slice().sort((a,b)=>a.detectors_used[0]-b.detectors_used[0]||
      a.detectors_used[1]-b.detectors_used[1]);
    const counts=rows=>rows.map(r=>r.counts[2]);
    const expected=counts(original), imported=counts(sorted);
    const records=input.slice(0,2).map((item,i)=>{
      const row=document.createElement('div');
      const fields=[tr('Row ','Fila ')+(start+i+1),item.basis.join(''),
        '('+item.detectors_used.join(',')+')',num(item.counts[2])];
      for(const text of fields){
        const el=document.createElement('span');
        el.textContent=text;
        row.append(el);
      }
      return row;
    });
    $('records').replaceChildren(...records);
    for(const [id,values] of [['reference',expected],['sorted',imported]]){
      $(id).replaceChildren(...values.map((x,i)=>{
        const n=document.createElement('b');
        n.textContent=num(x);
        n.classList.toggle('diff',x!==expected[i]);
        return n;
      }));
    }
    $('verdict').textContent=expected.every((x,i)=>x===imported[i])?
      tr('Counts match, even with a duplicate ID. Swap the rows to expose the error.',
         'Los conteos coinciden pese al ID duplicado. Intercambia las filas para ver el error.'):
      tr('The first two counts have traded places. The detector IDs are still tied.',
         'Los dos primeros conteos cambiaron de lugar. El ID sigue duplicado.');
    const labels=original.slice(0,2).map(r=>r.basis.join('')).join(tr(' and ',' y '));
    $('conflict').textContent=labels+tr(' both claim (0,1). The pair (0,3) is missing. The sort keeps the file order for tied IDs.',
      ' comparten el par (0,1). Falta el par (0,3). Al ordenar por ID, las filas empatadas conservan el orden del archivo.');
    const {merged,guard}=DETECTORS, total=merged.changed+merged.unchanged;
    const percentage=(100*merged.unchanged/total)+'%';
    $('fraction').textContent=percentage;
    $('bar').firstElementChild.style.width=percentage;
    $('tally').textContent=tr('The patch rejected all ','El parche rechazó los ')+num(guard.rejected)+
      tr(' malformed cases and preserved ',' ensayos con error y conservó los ')+num(guard.preserved)+
      tr(' valid controls.',' controles válidos.');
    $('audit').textContent='python -m sixstate.detector_audit '+filename();
    $('link').href='detectors.html?'+new URLSearchParams({
      mode:'duplicate',source,axes:pair,swap:Number(swapped),lang:es?'es':'en'});
  }

  function draw(){
    const data=sources[source], start=settings.indexOf(pair)*4;
    const rows=orders[key].filter(i=>i>=start&&i<start+4);
    $('setting').value=pair;
    $('duplicate').setAttribute('aria-pressed',String(duplicate));
    $('valid').setAttribute('aria-pressed',String(!duplicate));
    document.querySelectorAll('[data-valid]').forEach(el=>el.hidden=duplicate);
    document.querySelectorAll('[data-duplicate]').forEach(el=>el.hidden=!duplicate);
    const band=$(duplicate?'copyBand':'orderBand');
    if($('axesLabel').parentNode!==band)band.append($('axesLabel'));
    $('residuals').href='residuals.html?'+new URLSearchParams({source,lang:es?'es':'en'});
    if(duplicate)return drawDuplicate(start);
    $('permutation').value=key;
    $('paper').href=source==='illinois'?
      'https://research.physics.illinois.edu/QI/Photonics/tomography-files/tomo_chapter_2004.pdf#page=30':
      'https://arxiv.org/pdf/1005.1258#page=9';
    for(const id of ['rowsIn','rowsOut','wires'])$(id).replaceChildren();
    rows.forEach((index,j)=>{
      const dest=index-start, item=data.fixture.data[index], moved=dest!==j;
      const block=document.createElement('div'), label=document.createElement('b');
      label.textContent=item.basis.join('');
      block.append(label,document.createTextNode(num(item.counts[2])));
      block.title=tr('File row ','Fila ')+(orders[key].indexOf(index)+1)+
        tr(' to detectors ',' a detectores ')+item.detectors_used.join(' · ');
      block.classList.toggle('move',moved);
      $('rowsIn').append(block);
      for(const cls of ['back',moved?'move':'straight']){
        const path=document.createElementNS('http://www.w3.org/2000/svg','path');
        const from=25+j*50, to=25+dest*50;
        path.setAttribute('class',cls);
        path.setAttribute('d','M0 '+from+' C85 '+from+' 115 '+to+' 200 '+to);
        $('wires').append(path);
      }
    });
    for(let k=0;k<4;k++){
      const item=data.fixture.data[start+k], row=document.createElement('div');
      const ids=document.createElement('span'), count=document.createElement('b');
      ids.textContent='('+item.detectors_used.join(',')+')';
      count.textContent=num(item.counts[2]);
      row.classList.toggle('move',rows[k]!==start+k);
      row.append(ids,count);
      $('rowsOut').append(row);
    }
    const changed=rows.filter((v,j)=>v!==start+j).length;
    $('legend').textContent=tr('Rows moved in ','Filas que cambian de posición en ')+pair+
      ' · '+changed+'/4. '+tr('Pairs in parentheses are detector IDs.','Los pares entre paréntesis identifican los detectores.');
    const [base,warn]=data.base[key], [next,warnNext]=data.pr71[key];
    for(const [id,x] of [['before',base],['after',next]]){
      $(id).textContent=value(x);
      $(id).dataset.diff=String(x>1e-4);
    }
    $('solver').hidden=!(warn||warnNext);
    $('meaning').textContent=base>1e-4?
      tr('Only PR 71 stays within tolerance.','Solo el PR 71 se mantiene dentro de la tolerancia.'):
      key==='0123'?tr('Reference order for both fits.','Orden de referencia de ambos ajustes.'):
      tr('Both fits agree with their references despite the reordered rows.','Ambos ajustes coinciden con sus referencias pese al cambio de orden.');
    $('link').href='detectors.html?'+new URLSearchParams({source,order:key,axes:pair,lang:es?'es':'en'});
  }
  $('lang').onclick=()=>{es=!es;layout()};
  $('dataset').onchange=e=>{source=e.target.value;draw()};
  $('setting').onchange=e=>{pair=e.target.value;draw()};
  $('permutation').onchange=e=>{key=e.target.value;draw()};
  $('next').onclick=()=>{key=keys[(keys.indexOf(key)+1)%keys.length];draw()};
  $('ordered').onclick=()=>{key='0123';draw()};
  $('valid').onclick=()=>{duplicate=false;draw()};
  $('duplicate').onclick=()=>{duplicate=true;draw()};
  $('swap').onclick=()=>{swapped=!swapped;draw()};
  $('download').onclick=()=>save({...sources[source].fixture,data:selected()},source+'-test-'+key+'.json');
  $('broken').onclick=()=>save(example(),filename());
  function save(payload,filename){
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)+'\n'],{type:'application/json'}));
    a.download=filename;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
  layout();
})();
