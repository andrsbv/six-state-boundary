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

  function draw(){
    const data=sources[source], start=settings.indexOf(pair)*4;
    const rows=orders[key].filter(i=>i>=start&&i<start+4);
    $('setting').value=pair;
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
    $('residuals').href='residuals.html?'+new URLSearchParams({source,lang:es?'es':'en'});
    $('link').href='detectors.html?'+new URLSearchParams({source,order:key,axes:pair,lang:es?'es':'en'});
  }
  $('lang').onclick=()=>{es=!es;layout()};
  $('dataset').onchange=e=>{source=e.target.value;draw()};
  $('setting').onchange=e=>{pair=e.target.value;draw()};
  $('permutation').onchange=e=>{key=e.target.value;draw()};
  $('next').onclick=()=>{key=keys[(keys.indexOf(key)+1)%keys.length];draw()};
  $('ordered').onclick=()=>{key='0123';draw()};
  $('download').onclick=()=>{
    const payload={...sources[source].fixture,data:selected()};
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)+'\n'],{type:'application/json'}));
    a.download=source+'-test-'+key+'.json';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  layout();
})();
