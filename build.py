"""Self-contained financing/lending change-rate panel from the canonical Choice series."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
from market import bias_data, microcap_reference_rows, PRICE_FILE, SERIES
from trend import channel_data

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'data'
HTML=ROOT/'index.html'

def chart_data(path=OUT/'financing_accounts_daily.csv'):
    f=pd.read_csv(path,parse_dates=['date']).sort_values('date').set_index('date')
    columns=['financing_balance_yi','securities_lending_balance_yi']
    if f.index.duplicated().any() or f[columns].isna().any().any() or (f[columns]<=0).any().any():
        raise ValueError('Financing/lending series must contain unique dates and positive complete balances')
    changes=f[columns].pct_change(20,fill_method=None).dropna()*100
    anchors=pd.Series(f.index,index=f.index).shift(20)
    return [[d.strftime('%Y-%m-%d'),round(float(a),6),round(float(b),6),anchors.loc[d].strftime('%Y-%m-%d'),
             *[round(float(v),8) for v in f.loc[d,columns]],
             *[round(float(v),8) for v in f.loc[anchors.loc[d],columns]]]
            for d,a,b in changes.itertuples(name=None)]

CSS='''
.section-nav{display:flex;flex-wrap:wrap;gap:28px;margin:0 0 24px;border-bottom:1px solid var(--rule)}.section-nav a{font:500 14px var(--sans);color:var(--ink);text-decoration:none;padding:0 0 12px;border-bottom:2px solid transparent}.section-nav a:hover,.section-nav a:focus-visible{border-color:var(--ink)}.chart-group{scroll-margin-top:24px}.group-heading{font-size:22px;margin:36px 0 22px;letter-spacing:-.02em}.chart-group:first-of-type .group-heading{margin-top:0}@media(max-width:650px){.group-heading{font-size:20px;margin:28px 0 20px}.section-nav{gap:24px;margin-bottom:22px}}
.bias-note{font-size:12px;color:var(--muted);margin:4px 0 14px;line-height:1.7}.bias-legend{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px 20px;margin:10px 0 18px}.bias-legend label{display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer;min-height:36px;position:relative}.bias-legend input{position:absolute;opacity:0;width:1px;height:1px}.bias-legend input:focus-visible+.swatch{outline:2px solid var(--ink);outline-offset:3px}.bias-legend .swatch{width:24px;height:12px;flex:none;background:var(--series)}.bias-legend small{display:block;color:var(--muted);font-size:10px;letter-spacing:.04em}.bias-legend label>span:not(.swatch){min-width:0}.bias-legend input:not(:checked)~.swatch{opacity:.3}.bias-legend input:not(:checked)~span:not(.swatch){color:var(--muted)}.bias-legend input:not(:checked)~b{color:var(--muted)}.bias-legend b{margin-left:auto;font-weight:500;color:var(--series);white-space:nowrap}.bias-legend label:hover{background:var(--wash)}#bias .plot{height:370px}.bias-detail{display:flex;flex-wrap:wrap;gap:4px 24px;min-height:24px;color:var(--muted);font-size:11px;margin:5px 0 0}.bias-detail strong{font-weight:500;color:var(--ink)}.bias-date{font-size:12px;color:var(--muted);white-space:nowrap}.bias-detail:empty{display:none}@media(max-width:900px){.bias-legend{grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 20px}}@media(max-width:650px){.bias-legend{gap:2px 14px}.bias-legend label{display:grid;grid-template-columns:24px minmax(0,1fr);column-gap:6px;row-gap:1px;min-height:62px;align-content:center;font-size:11px}.bias-legend .swatch{grid-row:1 / 3}.bias-legend b{grid-column:2;font-size:11px;margin-left:0}.bias-note{font-size:11px}.bias-date{font-size:10px}#bias .plot{height:300px}.bias-legend .swatch{width:24px;height:12px}.bias-detail{font-size:10px;gap:3px 12px}}
.bias-reading{text-align:right}.bias-band{display:block;width:max-content;margin:3px 0 0 auto;padding:1px 5px;font-size:10px;font-weight:600;background:#fbefe1;color:#8b4c1d;border-radius:2px}.bias-band[hidden]{display:none}.bias-band[data-level="20"],.bias-band[data-level="25"]{background:#fae8e5;color:#963e36}.bias-band[data-level="25"]{background:#963e36;color:#fff}.plot .bias-threshold-label{fill:#945736;font-weight:600}@media(max-width:650px){.bias-reading{text-align:left}.bias-band{margin-left:0}}
.balance-readout{display:flex;gap:32px;margin:4px 0 12px;font-size:12px;line-height:1.6;color:var(--muted)}.balance-item{display:flex;align-items:baseline;gap:10px}.balance-item b{font-weight:500;color:var(--ink);font-size:13px}.balance-item .balance-label{white-space:nowrap}.balance-item time{margin-left:7px;font-size:11px}@media(max-width:850px){.balance-readout{gap:20px}.balance-item{display:block}.balance-item b{display:block}}@media(max-width:650px){.panel-head .reading{flex-direction:column;align-items:flex-end;gap:0}.balance-readout{justify-content:space-between;gap:8px;font-size:10px}.balance-item time{font-size:10px;margin-left:4px}.balance-item b{font-size:12px}}@media(max-width:370px){.panel-head h2{font-size:14px}}
main{max-width:1480px;padding:38px 48px 30px}header{padding:22px 0 20px}h1{font-size:32px}header p{justify-content:space-between;margin-top:8px}.toolbar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px 24px;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:14px 0;margin:0 0 24px}.ranges{display:flex;flex-wrap:wrap;gap:4px}.ranges button,.reset{font:500 12px var(--sans);border:1px solid transparent;color:var(--muted);background:transparent;padding:8px 11px;min-height:36px;border-radius:3px;cursor:pointer;transition:background .15s,color .15s}.ranges button:hover,.reset:hover{background:var(--wash);color:var(--ink)}.ranges button[aria-pressed=true]{background:var(--ink);color:#fff}.dates{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:12px}.dates label{display:flex;align-items:center;gap:7px}.dates input{font:12px var(--sans);color:var(--ink);background:#fff;border:1px solid var(--rule);border-radius:3px;padding:7px 8px;min-width:0;min-height:36px;width:139px}.date-error{margin:-12px 0 12px;font-size:12px;color:#aa4939}.date-error:empty{display:none}.panel{margin:0 0 24px;padding:0 0 20px;border-bottom:1px solid var(--rule)}.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:6px}.panel h2{margin:0;font-size:18px;display:flex;align-items:center;gap:10px}.swatch{display:inline-block;flex:none;width:24px;height:12px;background:var(--series)}.reading{display:flex;align-items:baseline;gap:14px;white-space:nowrap}.reading time{font-size:12px;color:var(--muted)}.reading strong{font-size:23px;line-height:1.3;letter-spacing:-.02em;font-weight:500;color:var(--series);min-width:96px;text-align:right}.plot{position:relative;height:290px;touch-action:pan-y}.plot svg{width:100%;height:100%;display:block;overflow:hidden;user-select:none}.plot text{font:11px var(--sans);fill:var(--muted)}.plot .series{stroke-width:1.7;stroke-linejoin:round;stroke-linecap:round}.plot .crosshair{pointer-events:none}.plot .axis-hit{cursor:ns-resize;touch-action:none}.plot:focus-visible{outline:2px solid var(--blue);outline-offset:3px}.plot .axis-hit:focus-visible{outline:none;stroke:var(--blue)}.panel-bottom{display:flex;justify-content:space-between;align-items:center;font-size:11px;color:var(--muted);margin-top:2px;gap:12px}.reset{font-size:11px;min-height:30px;padding:4px 8px}.axis-note{color:#7b8a95}.footer-note{font-size:11px;color:var(--muted);display:flex;justify-content:space-between;gap:8px 24px;flex-wrap:wrap;line-height:1.7;padding-top:0;margin-top:0;border:0}button:focus-visible,input:focus-visible{outline-offset:2px}@media(max-width:650px){main{padding:24px 16px 24px}header{padding:18px 0 16px}h1{font-size:27px}header p{font-size:11px;gap:3px 12px}.toolbar{padding:10px 0;gap:10px;margin-bottom:20px}.ranges{gap:3px}.ranges button{font-size:11px;padding:7px 10px;min-height:36px}.dates{width:100%;gap:8px;justify-content:space-between}.dates label{gap:5px}.dates input{width:126px;font-size:11px;padding:6px}.panel{margin-bottom:20px;padding-bottom:12px}.panel h2{font-size:16px;gap:8px}.reading{gap:8px}.reading time{font-size:10px}.reading strong{font-size:19px;min-width:78px}.plot{height:250px}.plot text{font-size:10px}.panel-bottom{font-size:10px}.axis-note{max-width:190px}.footer-note{font-size:10px;gap:5px}.panel-head{gap:8px}}@media(max-width:370px){.dates input{width:119px}.panel-head{align-items:flex-start}.reading{flex-direction:column;align-items:flex-end;gap:1px}.reading strong{font-size:19px}.plot{height:235px}}@media(max-width:340px){.dates label{flex-direction:column;align-items:flex-start;gap:3px;white-space:nowrap}.dates input{width:134px}}@media print{.toolbar,.panel-bottom{display:none}.plot{height:260px}.panel{break-inside:avoid}}
'''

JS=r'''
const DATA=JSON.parse(document.getElementById('series-data').textContent),NS='http://www.w3.org/2000/svg';
const BIAS=JSON.parse(document.getElementById('bias-data').textContent),biasMaps=BIAS.map(s=>new Map(s.rows.map(r=>[r[0],r])));
const CAP=JSON.parse(document.getElementById('cap-data').textContent);
const microLevels=JSON.parse(document.getElementById('micro-levels').textContent);
const returnSeries=[{id:'cap',color:'#28658a'},{id:'index',color:'#a85b28'},{id:'excess',color:'#287b70'}];
function rebaseMicro(rows){
 const base=rows[0];
 return rows.map(([date,cap,index])=>{
  const c=cap/base[1],i=index/base[2];
  return [date,100*(c-1),100*(i-1),100*(i/c-1)];
 });
}
const biasLevels=[10,15,20,25];
const signedBiasLevels=[...biasLevels.map(n=>-n),...biasLevels];
const financingLevels=[...DATA.slice(0,20).map(r=>[r[3],r[6]]),...DATA.map(r=>[r[0],r[4]])];
const precedingBalance=new Map(financingLevels.slice(1).map(([date],i)=>[date,financingLevels[i]]));
const TIMELINE=[...new Set([...financingLevels.map(r=>r[0]),...CAP.map(r=>r[0]),...JSON.parse(document.getElementById('trend-data')?.textContent||'[]').flatMap(s=>s.rows.map(r=>r[0])),...BIAS.flatMap(s=>s.rows.map(r=>r[0]))])].sort().map(d=>[d]);
const first=TIMELINE[0][0],last=TIMELINE.at(-1)[0],stamp=d=>Date.parse(d+'T00:00:00Z'),iso=t=>new Date(t).toISOString().slice(0,10);
const from=document.getElementById('from'),to=document.getElementById('to'),error=document.getElementById('date-error');
let state={from:Math.max(stamp(first),stamp(last.slice(0,4)+'-01-01')),to:stamp(last),selected:last,inspect:false},views=[],drag=null,frame=null;
const panels=[{key:1,id:'financing-balance',level:true,color:'#28658a',range:null},{key:1,id:'financing',color:'#28658a',range:null},{key:2,id:'lending',color:'#287b70',range:null},{id:'bias',multi:true,range:null},{id:'micro400-cap',cap:true,key:1,color:'#28658a',range:null},{id:'micro-returns',multi:true,returns:true,range:null}].filter(p=>document.getElementById(p.id));
function el(tag,attrs={},text){const n=document.createElementNS(NS,tag);for(const [k,v]of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n}
function pct(v){return (v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(2)+'%'}
function balance(v){return v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+' 亿元'}
function niceStep(span,count=5){const raw=span/count,p=10**Math.floor(Math.log10(raw)),n=raw/p;return (n<=1?1:n<=2?2:n<=2.5?2.5:n<=5?5:10)*p}
function extent(values){let lo=Math.min(0,...values),hi=Math.max(0,...values),pad=Math.max(.35,(hi-lo)*.08);lo-=pad;hi+=pad;return [lo,hi]}
function levelExtent(values){const lo=Math.min(...values),hi=Math.max(...values),pad=Math.max(1,(hi-lo)*.09);return [Math.max(0,lo-pad),hi+pad]}
function show(date,inspect=true){
 state.selected=date;state.inspect=inspect;
 for(const v of views){
  if(v.panel.returns){
   const r=v.rows.findLast(row=>row[0]<=date),section=document.getElementById(v.panel.id);
   section.querySelector('time').textContent=r?.[0]??'';
   const x=r?v.x(stamp(r[0])):0;
   v.line.style.display=r?'':'none';v.line.setAttribute('x1',x);v.line.setAttribute('x2',x);
   returnSeries.forEach((s,j)=>{
    section.querySelector(`[data-return-value="${j}"]`).textContent=r?pct(r[j+1]):'—';
    const dot=v.dots[j];if(!dot)return;
    const cy=r?v.y(r[j+1]):-1;dot.style.display=r&&cy>=v.T&&cy<=v.H-v.B?'':'none';
    dot.setAttribute('cx',x);dot.setAttribute('cy',cy);
   });
   continue;
  }
  if(v.panel.cap||v.panel.level){
   const r=v.rows.findLast(row=>row[0]<=date),section=document.getElementById(v.panel.id);
   section.querySelector('.reading time').textContent=r?.[0]??'';
   section.querySelector('.reading strong').textContent=r?balance(r[1]):'—';
   if(v.panel.level){
    section.querySelector('.reading time').textContent=r?'截至 '+r[0].slice(5)+' 收盘':'';
    const prev=r&&precedingBalance.get(r[0]);
    const change=prev?r[1]-prev[1]:null;
    section.querySelector('.daily-change').dataset.direction=change>0?'up':change<0?'down':'flat';
    section.querySelector('.daily-change').textContent=prev?(change>0?'+':'')+balance(change)+'　'+pct(100*change/prev[1]):'前一交易日余额暂无数据';
   }
   v.svg.setAttribute('aria-label',r?(v.panel.level?`${r[0]}，融资余额${balance(r[1])}`:`${r[0]}，${r[2]}只股票，平均总市值${balance(r[1])}`):'此日期暂无数据');
   v.dot.style.display=v.line.style.display=r?'':'none';
   if(r){const x=v.x(stamp(r[0]));v.line.setAttribute('x1',x);v.line.setAttribute('x2',x);v.dot.setAttribute('cx',x);v.dot.setAttribute('cy',v.y(r[1]))}
   continue
  }
  let i=v.rows.findLastIndex(r=>r[0]<=date);if(i<0){
   v.svg.setAttribute('aria-label','此日期暂无数据');
   const section=document.getElementById(v.panel.id);
   section.querySelectorAll('time').forEach(n=>n.textContent='');
   section.querySelectorAll('.reading strong,.balance-item b').forEach(n=>n.textContent='—');
   for(const node of [v.dot,v.line,v.lookback,v.anchorTag])node.style.display='none';
   continue
  }
  v.line.style.display='';
  if(v.panel.multi){showBias(v,date,inspect);continue}
  const r=v.rows[i],x=v.x(stamp(r[0])),y=v.y(r[v.panel.key]),anchorX=v.x(stamp(r[3])),inside=anchorX>=v.L;
  v.line.setAttribute('x1',x);v.line.setAttribute('x2',x);v.dot.setAttribute('cx',x);v.dot.setAttribute('cy',y);v.dot.style.display=y>=v.T&&y<=v.H-v.B?'':'none';
  v.lookback.style.display=inspect?'':'none';v.anchorTag.style.display=inspect?'':'none';
  v.lookback.setAttribute('data-anchor-date',r[3]);v.lookback.setAttribute('data-selected-date',r[0]);
  v.band.setAttribute('x',Math.max(v.L,anchorX));v.band.setAttribute('width',Math.max(0,x-Math.max(v.L,anchorX)));
  v.anchorLine.setAttribute('x1',anchorX);v.anchorLine.setAttribute('x2',anchorX);v.anchorLine.style.display=inside?'':'none';
  v.anchorText.textContent=`${inside?'':'← '}T−20 · ${r[3]}`;
  const tagWidth=v.anchorText.getComputedTextLength()+12,tagX=Math.max(v.L,Math.min(v.W-v.R-tagWidth,anchorX-tagWidth/2));
  v.anchorTag.setAttribute('transform',`translate(${tagX},0)`);v.anchorBack.setAttribute('width',tagWidth);
  const section=document.getElementById(v.panel.id),current=r[v.panel.key+3],previous=r[v.panel.key+5];
  section.querySelector('.reading time').textContent=r[0];section.querySelector('.reading strong').textContent=pct(r[v.panel.key]);
  section.querySelector('.balance-current time').textContent=r[0];section.querySelector('.balance-current b').textContent=balance(current);
  section.querySelector('.balance-previous time').textContent=r[3];section.querySelector('.balance-previous b').textContent=balance(previous);
  v.svg.setAttribute('aria-label',`${v.panel.key===1?'融资':'融券'}余额20个交易日变化率，${r[0]}，${pct(r[v.panel.key])}；当日余额${balance(current)}；20个交易日前${r[3]}余额${balance(previous)}`);
 }
}
function showBias(v,date,inspect){
 const x=v.x(stamp(date));v.line.setAttribute('x1',x);v.line.setAttribute('x2',x);
 document.querySelector('#bias .bias-date').textContent=date;
 const detail=[];
 BIAS.forEach((s,j)=>{const r=biasMaps[j].get(date),checked=document.querySelector(`[data-bias="${j}"]`).checked;
  document.querySelector(`[data-bias-value="${j}"]`).textContent=r?pct(r[1]):(s.rows.length&&date>s.rows.at(-1)[0]?'待更新':'—');
  const band=document.querySelector(`[data-bias-band="${j}"]`),level=r?biasLevels.findLast(n=>Math.abs(r[1])>=n):undefined;
  band.hidden=level===undefined;
  band.dataset.level=level??'';
  band.textContent=level===undefined?'':`${r[1]<0?'≤ −':'≥ +'}${level}%`;
  const dot=v.dots[j];if(dot){const cy=r?v.y(r[1]):-1;dot.style.display=r&&cy>=v.T&&cy<=v.H-v.B?'':'none';if(r){dot.setAttribute('cx',x);dot.setAttribute('cy',cy)}}
  const label=document.querySelector(`[data-bias="${j}"]`).closest('label');
  const reference=r&&s.reference_through&&date<=s.reference_through;
  const source=reference?'自建微盘400':s.code;
  label.querySelector('small').textContent=source;
  label.title=r?`${s.name} · ${source}\n价格日期 ${r[4]} · ${reference?'参考点位':'收盘价'} ${r[2]} · MA60 ${r[3].toFixed(4)}`:`${s.name} · ${s.code} · 此日期暂无数据；最新已发布 ${s.rows.at(-1)?.[0]??"—"}`;
  if(r&&checked)detail.push(`${s.name} ${pct(r[1])}${level===undefined?'':`（${band.textContent}）`}`);
 });
 v.svg.setAttribute('aria-label',`${date}，60日乖离率，${detail.join('，')}`);
 const selected=BIAS.map((s,j)=>({s,r:biasMaps[j].get(date),j})).filter(o=>o.r&&document.querySelector(`[data-bias="${o.j}"]`).checked);
 document.querySelector('#bias .bias-detail').innerHTML=inspect?selected.map(({s,r})=>`<span><strong>${s.name}</strong> · ${r[4]} ${s.reference_through&&r[0]<=s.reference_through?'自建微盘400参考点位':'收盘价'} ${r[2].toLocaleString('en-US',{maximumFractionDigits:3})} · MA60 ${r[3].toLocaleString('en-US',{maximumFractionDigits:3})}</span>`).join(''):'';
}
function xTicks(rows,width){const start=state.from,end=state.to,days=(end-start)/86400000,result=[];
 if(days>365*2){for(let year=+rows[0][0].slice(0,4);year<=+rows.at(-1)[0].slice(0,4);year++)for(const month of [0,5]){const t=Date.UTC(year,month,1);if(t>=start&&t<=end)result.push([t,`${year}-${month+1}`])}}
 else if(days>90){let d=new Date(start);d.setUTCDate(1);for(;+d<=end;d.setUTCMonth(d.getUTCMonth()+1)){if(+d>=start)result.push([+d,`${d.getUTCFullYear()}-${d.getUTCMonth()+1}`])}}
 else{const count=Math.max(2,Math.floor(width/90));for(let i=0;i<count;i++){const r=rows[Math.round(i*(rows.length-1)/(count-1))];result.push([stamp(r[0]),r[0].slice(5)])}}
 const stride=Math.max(1,Math.ceil(result.length*62/width));return result.map((r,i)=>[...r,i%stride===0]);}
function draw(panel,rows){const host=document.querySelector(`#${panel.id} .plot`),W=host.clientWidth,H=host.clientHeight,L=26,R=W<500?64:78,T=17,B=29,P=W-L-R;host.replaceChildren();
 const series=panel.returns?returnSeries:BIAS, control=panel.returns?'return':'bias';
 const pointValue=(r,j)=>panel.returns?r[j+1]:biasMaps[j].get(r[0])?.[1];
 const active=panel.multi?series.map((s,j)=>j).filter(j=>document.querySelector(`[data-${control}="${j}"]`).checked):[];
 const values=panel.multi?active.flatMap(j=>rows.map(r=>pointValue(r,j)).filter(v=>v!==undefined)):rows.map(r=>r[panel.key]);
 let [lo,hi]=panel.range??(panel.level?levelExtent(values):extent(values.length?values:[0]));const start=state.from,end=state.to;const x=t=>L+(t-start)/Math.max(86400000,end-start)*P,y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
 const svg=el('svg',{viewBox:`0 0 ${W} ${H}`,role:'img','data-y-min':lo,'data-y-max':hi});host.appendChild(svg);
 const defs=el('defs'),clip=el('clipPath',{id:'clip-'+panel.id});clip.appendChild(el('rect',{x:L,y:T,width:P,height:H-T-B}));defs.appendChild(clip);svg.appendChild(defs);
 const step=niceStep(hi-lo),lastValue=panel.multi?NaN:rows.at(-1)[panel.key],latestY=y(lastValue),latestVisible=latestY>=T&&latestY<=H-B;
 const guides=panel.multi&&!panel.returns&&values.length?signedBiasLevels.filter(v=>v>=lo&&v<=hi):[];
 for(let v=Math.ceil(lo/step)*step;v<=hi+step*1e-7;v+=step){const cy=y(v);if(guides.some(n=>Math.abs(n-v)<1e-8))continue;svg.appendChild(el('line',{x1:L,x2:W-R,y1:cy,y2:cy,stroke:Math.abs(v)<1e-8?'#a8b1b6':'#e4e8eb','stroke-width':Math.abs(v)<1e-8?1:.7}));if((!latestVisible||Math.abs(cy-latestY)>17)&&!guides.some(n=>Math.abs(cy-y(n))<14))svg.appendChild(el('text',{x:W-R+10,y:cy+4},`${Math.abs(v)<1e-8?0 :+v.toFixed(2)}${(panel.cap||panel.level)?'亿':'%'}`))}
 for(const guide of guides){const cy=y(guide);
  svg.appendChild(el('line',{x1:L,x2:W-R,y1:cy,y2:cy,stroke:'#c08c6a','stroke-width':.8,'stroke-dasharray':'4 4',class:'bias-threshold','data-level':guide}));
  if(Math.abs(y(5)-y(0))>=14)svg.appendChild(el('text',{x:W-R+10,y:cy+4,class:'bias-threshold-label'},`${guide<0?'−':'+'}${Math.abs(guide)}%`));
 }
 for(const [t,label,visible]of xTicks(rows,P)){const cx=x(t);svg.appendChild(el('line',{x1:cx,x2:cx,y1:T,y2:H-B,stroke:'#e4e8eb','stroke-width':.7,class:'x-grid'}));if(visible)svg.appendChild(el('text',{x:cx,y:H-8,'text-anchor':'middle',class:'x-label'},label))}
 const g=el('g',{'clip-path':`url(#clip-${panel.id})`});svg.appendChild(g);const path=panel.multi?'':rows.map((r,i)=>(i?'L':'M')+x(stamp(r[0])).toFixed(2)+','+y(r[panel.key]).toFixed(2)).join(' ');
 const lookback=el('g',{class:'lookback',style:'display:none;pointer-events:none'}),band=el('rect',{y:T,height:H-T-B,fill:panel.color,opacity:.055,class:'lookback-band'}),anchorLine=el('line',{y1:T,y2:H-B,stroke:panel.color,'stroke-opacity':.5,'stroke-dasharray':'2 4',class:'lookback-line'});lookback.append(band,anchorLine);g.appendChild(lookback);
 const dots={};
 if(panel.multi){
  for(const j of active){let started=false;const commands=[];for(const r of rows){const value=pointValue(r,j);if(value===undefined){started=false;continue}commands.push((started?'L':'M')+x(stamp(r[0])).toFixed(2)+','+y(value).toFixed(2));started=true}
   if(commands.length){g.appendChild(el('path',{d:commands.join(' '),stroke:series[j].color,fill:'none',class:panel.returns?'return-series':'bias-series','stroke-width':1.7,'stroke-linejoin':'round','data-series':series[j].id}));dots[j]=el('circle',{r:3,fill:series[j].color,stroke:'#fff','stroke-width':1,class:'crosshair'});}
  }
  if(!values.length)svg.appendChild(el('text',{x:L+P/2,y:H/2,'text-anchor':'middle'},active.length?'此区间暂无可用数据':'勾选上方标的查看曲线'));
 }else g.appendChild(el('path',{d:path,stroke:panel.color,fill:'none',class:'series'}));
 const anchorTag=el('g',{class:'lookback-label',style:'display:none;pointer-events:none'}),anchorBack=el('rect',{y:0,height:16,rx:2,fill:'#f2f4f5'}),anchorText=el('text',{x:6,y:12,style:'font-size:10px;fill:#475760'});anchorTag.append(anchorBack,anchorText);svg.appendChild(anchorTag);
 if(latestVisible){const b=el('g',{class:'latest-badge'});b.appendChild(el('rect',{x:W-R+4,y:latestY-11,width:R-7,height:22,rx:2,fill:panel.color}));b.appendChild(el('text',{x:W-R/2+1,y:latestY+4,'text-anchor':'middle',style:'fill:#ffffff;font-size:10px;font-weight:650'},(panel.cap||panel.level)?lastValue.toFixed(2)+' 亿':pct(lastValue)));svg.appendChild(b)}
 const line=el('line',{y1:T,y2:H-B,stroke:'#8da1af','stroke-dasharray':'3 4',class:'crosshair'}),dot=el('circle',{r:3.5,fill:panel.color,stroke:'#fff','stroke-width':1.5,class:'crosshair'});g.append(line);if(panel.multi)g.append(...Object.values(dots));else g.appendChild(dot);
 const axis=el('rect',{x:W-R,y:T,width:R,height:H-T-B,fill:'transparent',class:'axis-hit',tabindex:0,role:'button','aria-label':'纵轴：拖动缩放，Shift拖动平移；双击或Home恢复自动；加减键缩放'});svg.appendChild(axis);
 const view={panel,rows,host,svg,x,y,lo,hi,W,H,L,R,T,B,line,dot,lookback,band,anchorLine,anchorTag,anchorBack,anchorText,dots};views.push(view);
 function point(e){if(drag)return;const mx=e.clientX-host.getBoundingClientRect().left;if(mx>W-R||mx<L)return;const target=start+(mx-L)/P*(end-start);let l=0,r=rows.length-1;while(l<r){const m=(l+r)>>1;if(stamp(rows[m][0])<target)l=m+1;else r=m}if(l>0&&Math.abs(stamp(rows[l-1][0])-target)<Math.abs(stamp(rows[l][0])-target))l--;show(rows[l][0])}
 svg.addEventListener('pointermove',point);svg.addEventListener('pointerdown',point);svg.addEventListener('pointerleave',e=>{if(!drag&&e.pointerType==='mouse')show(rows.at(-1)[0],false)});
 axis.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();drag={panel,id:e.pointerId,startY:e.clientY,lo,hi,pan:e.shiftKey,height:H-T-B};host.setPointerCapture(e.pointerId)});
 axis.addEventListener('dblclick',e=>{e.preventDefault();panel.range=null;render()});
 axis.addEventListener('wheel',e=>{e.preventDefault();const span=(hi-lo)*Math.exp(Math.max(-.5,Math.min(.5,e.deltaY*.002))),mid=(lo+hi)/2;panel.range=[mid-span/2,mid+span/2];render()},{passive:false});
 axis.addEventListener('keydown',e=>{let span=hi-lo,mid=(lo+hi)/2;if(e.key==='Home')panel.range=null;else if(['+','=','-','_'].includes(e.key)){span*=e.key==='+'||e.key==='='?.8:1.25;panel.range=[mid-span/2,mid+span/2]}else if(e.key==='ArrowUp'||e.key==='ArrowDown'){const shift=span*.1*(e.key==='ArrowUp'?1:-1);panel.range=[lo+shift,hi+shift]}else return;e.preventDefault();e.stopPropagation();render();host.querySelector('.axis-hit').focus()});
}
function render(){const rows=TIMELINE.filter(r=>stamp(r[0])>=state.from&&stamp(r[0])<=state.to);if(!rows.length)return;views=[];panels.forEach(p=>{const pr=p.returns?rebaseMicro(microLevels.filter(r=>stamp(r[0])>=state.from&&stamp(r[0])<=state.to)):p.multi?rows:(p.cap?CAP:p.level?financingLevels:DATA).filter(r=>stamp(r[0])>=state.from&&stamp(r[0])<=state.to);if(pr.length){draw(p,pr);document.querySelector(`#${p.id} .period`).textContent=`${pr[0][0]} — ${pr.at(-1)[0]}`}else{document.querySelector(`#${p.id} .plot`).textContent='此区间暂无数据';document.querySelector(`#${p.id} .period`).textContent='';document.querySelectorAll(`#${p.id} time`).forEach(n=>n.textContent='');document.querySelectorAll(`#${p.id} .reading strong,#${p.id} [data-return-value]`).forEach(n=>n.textContent='—');document.querySelectorAll(`#${p.id} .balance-readout b`).forEach(n=>n.textContent='—');document.querySelectorAll(`#${p.id} .balance-readout time`).forEach(n=>n.textContent='')}});show(state.selected>=rows[0][0]&&state.selected<=rows.at(-1)[0]?state.selected:rows.at(-1)[0],state.inspect);window.renderTrendChannels?.(state.from,state.to)}
function apply(a,b,preset=''){const rows=TIMELINE.filter(r=>stamp(r[0])>=a&&stamp(r[0])<=b);if(!Number.isFinite(a)||!Number.isFinite(b)||a>b||rows.length<2){error.textContent='请选择至少包含两个交易日的有效区间。';return false}error.textContent='';state.from=Math.max(stamp(first),a);state.to=Math.min(stamp(last),b);state.selected=rows.at(-1)[0];state.inspect=false;from.value=iso(state.from);to.value=iso(state.to);panels.forEach(p=>p.range=null);document.querySelectorAll('[data-range]').forEach(n=>n.setAttribute('aria-pressed',String(n.dataset.range===preset)));render();return true}
for(const input of [from,to]){input.min=first;input.max=last;input.addEventListener('change',()=>apply(stamp(from.value),stamp(to.value)))}
document.querySelectorAll('[data-range]').forEach(button=>button.addEventListener('click',()=>{const key=button.dataset.range;let d=new Date(stamp(last));if(key==='all')d=new Date(stamp(first));else if(['2015','2017'].includes(key))d=new Date(key+'-01-01T00:00:00Z');else if(key==='ytd')d=new Date(Date.UTC(d.getUTCFullYear(),0,1));else if(key.endsWith('m'))d.setUTCMonth(d.getUTCMonth()-parseInt(key));else d.setUTCFullYear(d.getUTCFullYear()-parseInt(key));apply(+d,stamp(last),key)}));
for(const p of panels){document.querySelector(`#${p.id} .reset`).addEventListener('click',()=>{p.range=null;render()});document.querySelector(`#${p.id} .plot`).addEventListener('keydown',e=>{const rows=views.find(v=>v.panel===p)?.rows;if(!rows?.length)return;let i=rows.findIndex(r=>r[0]===state.selected);if(e.key==='ArrowLeft')i--;else if(e.key==='ArrowRight')i++;else if(e.key==='Home')i=0;else if(e.key==='End')i=rows.length-1;else return;e.preventDefault();show(rows[Math.max(0,Math.min(rows.length-1,i))][0])})}
window.addEventListener('pointermove',e=>{if(!drag||drag.id!==e.pointerId)return;e.preventDefault();const d=drag,delta=e.clientY-d.startY,mid=(d.lo+d.hi)/2;if(d.pan){const shift=delta/d.height*(d.hi-d.lo);d.panel.range=[d.lo+shift,d.hi+shift]}else{const span=Math.max(.1,Math.min(5000,(d.hi-d.lo)*Math.exp(delta*.008)));d.panel.range=[mid-span/2,mid+span/2]}if(!frame)frame=requestAnimationFrame(()=>{frame=null;render()})},{passive:false});
for(const event of ['pointerup','pointercancel'])window.addEventListener(event,e=>{if(drag?.id===e.pointerId){const host=document.querySelector(`#${drag.panel.id} .plot`);if(host.hasPointerCapture(e.pointerId))host.releasePointerCapture(e.pointerId);drag=null}});
document.querySelectorAll('[data-return]').forEach(input=>input.addEventListener('change',()=>{panels.find(p=>p.returns).range=null;render()}));
document.querySelectorAll('[data-bias]').forEach(input=>input.addEventListener('change',()=>{panels.find(p=>p.multi).range=null;render()}));
let resize;new ResizeObserver(()=>{clearTimeout(resize);resize=setTimeout(render,60)}).observe(document.querySelector('main'));
if(document.getElementById('micro400-cap'))apply(stamp('2015-01-01'),state.to,'2015');else apply(state.from,state.to,'ytd');

'''

def publish_text(path,content):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(content)
    temporary.replace(path)

def build(source=OUT/'financing_accounts_daily.csv',output=HTML):
    data=chart_data(source)
    bias=[s for s in bias_data() if not s["id"].startswith("etf")]
    microcap=next(s for s in bias if s['id']=='microcap')
    calendar=pd.read_csv(PRICE_FILE,usecols=['date','id']).query("id=='csi300'").date
    reference=microcap_reference_rows(microcap['rows'][0][0],calendar)
    microcap['reference_through']=reference[-1][0]
    microcap['rows']=reference+microcap['rows']
    etfs=[s for s in SERIES if s["id"].startswith("etf") or s["id"] in ("star","chinext")]
    trends=channel_data()
    trend_css=(ROOT/'assets/trend.css').read_text()
    trend_js=(ROOT/'assets/trend.js').read_text()
    etf_css=(ROOT/"assets/etf.css").read_text()
    etf_js=(ROOT/"assets/etf.js").read_text()
    columns=[("名称",None),("代码","code"),("现价","price"),("涨跌幅","change"),("当日成交额(亿)","amount"),("昨日成交额(亿)","yesterday"),("近4日均额(亿)","average"),("同刻倍数","ratio"),("最强15分钟","best"),("最长放量","duration"),("行情时间",None),("状态",None)]
    heads="".join(f'<th scope="col"><button type="button" data-sort="{key}">{label}</button></th>' if key else f'<th scope="col">{label}</th>' for label,key in columns)
    etf_panel=f'''<section class="etf-panel" id="etf-monitor"><div class="etf-head"><div class="etf-tools"><span class="etf-status" role="status">连接行情</span><button class="etf-refresh" type="button">立即刷新</button><button class="etf-pause" type="button">暂停刷新</button></div></div><div class="etf-scroll" tabindex="0" role="region" aria-label="12只ETF实时行情，可横向滚动"><table class="etf-table"><thead><tr>{heads}</tr></thead><tbody></tbody></table></div><p class="etf-note">同刻倍数＝今日截至该分钟成交额 ÷ 前4个完整交易日同刻均额；最强15分钟＝今日已完成15分钟窗口中，相对历史相同时段均额的最大倍数。最长放量＝15分钟倍数≥2的最长连续分钟数，不跨午休。历史接口仅提供前4日，不是20日均值。<br>公共行情可能延迟，以各行行情时间为准；异常时保留上次值并标记。后台页面暂停请求，回到页面自动更新。手机可左右滑动表格。</p></section>'''
    shared=(ROOT/'assets/report.css').read_text()
    status=json.loads((ROOT/'data/status.json').read_text())
    market_latest=max(s["rows"][-1][0] for s in bias if s["rows"])
    balance_latest=data[-1][0]
    publications=status.get('exchange_publications',{})
    exchange_note=''
    if publications:
        details=' · '.join(f"{v['name']} {v['date']}：融资 {v['financing_balance_yi']:,.2f} 亿元" for v in publications.values())
        exchange_note=f'<p class="bias-note" id="exchange-publications">分市场最新发布：{details}<br>下方曲线为账户汇总口径；分市场数据单独列示，不将不同日期或不同口径拼成全市场余额。</p>'
    checked=datetime.fromisoformat(status['checked_at_utc']).astimezone(ZoneInfo('Asia/Shanghai')).strftime('%Y-%m-%d %H:%M')
    buttons=''.join(f'<button type="button" data-range="{v}" aria-pressed="false">{label}</button>' for v,label in [('1m','1个月'),('3m','3个月'),('6m','6个月'),('ytd','YTD'),('1y','1年'),('3y','3年'),('5y','5年'),('2017','2017至今'),('2015','2015至今'),('all','全部')])
    charts=''.join(f'''<section class="panel" id="{key}" style="--series:{color}"><div class="panel-head"><h2><span class="swatch" aria-hidden="true"></span>{title}</h2><div class="reading"><time></time><strong></strong></div></div><div class="balance-readout"><div class="balance-item balance-current"><span class="balance-label">当日余额<time></time></span><b></b></div><div class="balance-item balance-previous"><span class="balance-label">T−20余额<time></time></span><b></b></div></div><div class="plot" tabindex="0" role="group" aria-label="{title}曲线，左右方向键查看日期"></div><div class="panel-bottom"><span class="period"></span><button type="button" class="reset" aria-label="{title}恢复自动纵轴">自动纵轴</button></div></section>''' for key,title,color in [('financing','融资余额20日变化率','#28658a'),('lending','融券余额20日变化率','#287b70')])
    legends=''.join(f'<label style="--series:{item["color"]}"><input type="checkbox" data-bias="{i}" {"checked" if item.get("default",True) else ""} aria-label="显示{item["name"]}"><span class="swatch" aria-hidden="true"></span><span>{item["name"]}<small>{item["code"]}</small></span><b class="bias-reading"><span data-bias-value="{i}"></span><span class="bias-band" data-bias-band="{i}" hidden></span></b></label>' for i,item in enumerate(bias))
    bias_chart=f'''<section class="panel" id="bias"><div class="panel-head"><h2>60日乖离率</h2><time class="bias-date"></time></div><p class="bias-note">微盘股乖离率在 2016-03-31 前采用自建微盘400，此后采用米筐 866006.RI。两段分别计算 60 日乖离率。ETF 使用未复权收盘价。</p><div class="bias-legend">{legends}</div><div class="plot" tabindex="0" role="group" aria-label="{len(bias)}个标的的60日乖离率，左右方向键逐日查看"></div><div class="panel-bottom"><span class="period"></span><button type="button" class="reset">自动纵轴</button></div><div class="bias-detail"></div></section>'''
    toolbar=f'''<div class="toolbar"><div class="ranges" role="group" aria-label="时间范围">{buttons}</div><div class="dates"><label>起始<input type="date" id="from" aria-label="起始日期"></label><label>结束<input type="date" id="to" aria-label="结束日期"></label></div></div><p id="date-error" class="date-error" role="alert"></p>'''
    trend_cards=''.join(f'<article class="trend-card" id="trend-{item["id"]}"><div class="trend-title"><h3>{item["name"]}</h3><time></time></div><div class="trend-stats">'+''.join(f'<div><span>{label}</span><b>—</b></div>' for label in ['收盘点位','动态中轨','相对中轨','相对下轨'])+'</div><p class="trend-state"></p><div class="trend-plot" tabindex="0" role="group" aria-label="'+item['name']+'趋势通道，左右键查看逐日数据"></div><p class="trend-detail" aria-live="polite"></p></article>' for item in trends)
    trend_section='<section class="chart-group" id="trend-section"><div class="trend-legend"><span><i style="--c:#28658a"></i>指数收盘</span><span><i style="--c:#76561c"></i>动态中轨（虚线）</span><span><i style="--c:#887c60"></i>上下轨 ±10%</span></div><div class="trend-grid">'+trend_cards+'</div><details class="trend-method"><summary>计算口径</summary><p>每日使用截至当日收盘的最近500个交易日，对数价格做L1分段趋势拟合（λ＝200），仅记录当日端点，历史端点不随未来价格重画。下轨＝中轨×90%，上轨＝中轨×110%。首次收盘跌破下轨开始一轮，首次收盘回到动态中轨结束；期间反复跌破不重复计数。回到动态中轨可能来自价格反弹或中轨下移。各指数按自身最后已发布的完整交易日更新；未发布的收盘不填充。区间选择仅改变展示，不改变计算窗口。</p></details></section>'
    cap=pd.read_csv(OUT/'micro400_mean_cap.csv')[['date','mean_cap_100m_cny','members']].values.tolist()
    cap_chart='<section class="panel" id="micro400-cap" style="--series:#28658a"><div class="panel-head"><h2>微盘400平均总市值</h2><div class="reading"><time></time><strong></strong></div></div><p class="bias-note">每周首个交易日按前收盘总市值选取最小400只，逐日计算成分股收盘总市值的算术平均。单位为亿元。</p><div class="plot" tabindex="0" role="group" aria-label="微盘400平均总市值，左右键逐日查看"></div><div class="panel-bottom"><span class="period"></span><button type="button" class="reset">自动纵轴</button></div></section>'
    prices=pd.read_csv(PRICE_FILE).query("id=='microcap'").set_index('date').close.sort_index()
    early=pd.read_csv(OUT/'micro400_bias_reference.csv').set_index('date').close
    anchor=prices.index[0]
    prices=pd.concat([early[early.index<anchor]*prices.iloc[0]/early.loc[anchor],prices])
    caps=pd.Series({d:v for d,v,_ in cap},name='cap')
    levels=pd.concat([caps,prices.rename('index')],axis=1,join='inner').sort_index().dropna()
    if levels.empty or (levels<=0).any().any() or not levels.index.is_unique:
        raise ValueError('Invalid common microcap history')
    micro_levels=levels.reset_index().values.tolist()
    labels=[('微盘400平均总市值涨跌幅','#28658a'),('微盘股指数涨跌幅','#a85b28'),('指数相对平均市值超额','#287b70')]
    return_legend=''.join(f'<label style="--series:{color}"><input type="checkbox" checked data-return="{j}" aria-label="显示{name}"><span class="swatch"></span><span>{name}</span><b data-return-value="{j}"></b></label>' for j,(name,color) in enumerate(labels))
    returns_chart=f'''<section class="panel" id="micro-returns"><div class="panel-head"><h2>微盘股指数与平均市值 · 区间涨跌幅</h2><time class="bias-date"></time></div><p class="bias-note">区间首个共同交易日归零。超额按指数累计增长倍数除以平均市值累计增长倍数，再减一。2015-12-31 前指数采用自建微盘400，此后采用米筐 866006.RI。</p><div class="bias-legend">{return_legend}</div><div class="plot" tabindex="0" role="group" aria-label="微盘区间收益，左右键逐日查看"></div><div class="panel-bottom"><span class="period"></span><button type="button" class="reset">自动纵轴</button></div></section>'''
    balance_chart='<section class="panel" id="financing-balance" style="--series:#28658a"><div class="panel-head"><h2><span class="swatch" aria-hidden="true"></span>沪深两市融资余额</h2><div class="reading"><time></time><strong></strong></div></div><p class="daily-change bias-note"></p><div class="plot" tabindex="0" role="group" aria-label="融资余额，单位亿元，左右键逐日查看"></div><div class="panel-bottom"><span class="period"></span><button type="button" class="reset">自动纵轴</button></div></section>'
    margin=f'<section id="margin-section">{balance_chart}{exchange_note}{charts}</section>'
    pages=[
        ('etf','ETF实时监控',etf_panel,{'etf-specs':etfs},etf_css,etf_js),
        ('bias','市场乖离率',bias_chart,{'bias-data':bias},'',JS),
        ('microcap','微盘趋势',cap_chart+returns_chart,{'cap-data':cap,'micro-levels':micro_levels},'',JS),
        ('trend','趋势轨道',trend_section,{'trend-data':trends},trend_css,JS+'\n'+trend_js),
        ('margin','融资融券',margin,{'series-data':data},'',JS),
    ]
    # The directory consumes a small close-of-day extract from the same panel inputs.
    highlights={}
    def history(key, rows, column):
        highlights[key]=[[r[0],round(r[column],4)] for r in rows[-60:]]
    history('bias',next(s for s in bias if s['id']=='csi1000')['rows'],1)
    recent=micro_levels[-60:]
    base_cap,base_index=recent[0][1:]
    highlights['micro_excess']=[[d,round(100*((index/base_index)/(value/base_cap)-1),5)] for d,value,index in recent]
    history('microcap',cap,1)
    history('margin',data,4)
    highlights['trend']=[[r[0],round(r[1],2),round(r[2],2)] for r in next(s for s in trends if s['id']=='csi1000')['rows'][-60:]]
    for key,series in [('bias_pair',bias),('trend_pair',trends)]:
        pair={}
        for item in series:
            if item['id'] in ('microcap','csi1000'):
                pair[item['id']]=[[r[0],round(r[1] if key=='bias_pair' else 100*(r[1]/r[2]-1),5)]
                                  for r in item['rows'][-60:]]
        highlights[key]=pair
    closing_prices=pd.read_csv(PRICE_FILE)
    quotes=[]
    for spec in etfs[:3]:
        recent=closing_prices.loc[closing_prices.id==spec['id']].sort_values('date').tail(2)
        if len(recent)==2:
            earlier,latest=recent.iloc[0],recent.iloc[1]
            quotes.append([spec['name'],spec['code'],latest.date,float(latest.close),round((latest.close/earlier.close-1)*100,2)])
    highlights['etf']=quotes
    publish_text(Path(output).with_name('preview.json'),json.dumps(highlights,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    theme=(ROOT/'assets/tztzpub.css').read_text()
    mast=(ROOT/'assets/masthead.html').read_text()
    for slug,title,body,payload,css,script in pages:
        if slug!='etf':
            for key in ('series-data','bias-data','cap-data','micro-levels'):
                payload.setdefault(key,[])
        blobs=''.join(f'<script type="application/json" id="{k}">{json.dumps(v,ensure_ascii=False,separators=(",",":"),allow_nan=False)}</script>' for k,v in payload.items())
        subtitle='融资融券截至 '+balance_latest if slug=='margin' else '最近核查 '+checked+'（北京）'
        if slug=='etf':subtitle='交易时段更新 · 以各品种行情时间为准'
        html=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · TZTZPUB</title><style>{shared}{CSS}{css}{theme}</style>{mast.replace(f'data-page="{slug}"',f'data-page="{slug}" aria-current="page"')}<main><header><h1>{title}</h1><p>{subtitle}</p></header>{toolbar if slug!='etf' else ''}{body}</main>{blobs}<script>{script}</script></html>'''
        publish_text(Path(output).with_name(slug+'.html'),html)
    aliases={'etf-monitor':'etf','market-section':'bias','bias':'bias','micro400-cap':'microcap','micro-returns':'microcap','trend-section':'trend','margin-section':'margin','financing':'margin','lending':'margin'}
    Path(output).write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>看板首页</title><script>const dest='+json.dumps(aliases)+'[location.hash.slice(1)];location.replace(dest?dest+".html":"https://tztzpub.github.io/");</script><a href="https://tztzpub.github.io/">看板首页</a></html>')
if __name__=='__main__':build()
