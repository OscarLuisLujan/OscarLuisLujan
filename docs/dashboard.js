'use strict';
const $=s=>document.querySelector(s);
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const colors=['#7C3AED','#A78BFA','#C4B5FD','#5B21B6','#D8B4FE','#9365C8'];
const fmt=new Intl.NumberFormat('es-BO'),monthName=new Intl.DateTimeFormat('es-BO',{month:'long',year:'numeric',timeZone:'UTC'}),shortMonth=new Intl.DateTimeFormat('es-BO',{month:'short',timeZone:'UTC'});
let data=null,period=12,selected=null,selectedLanguage=null;
function element(tag,cls,text){let e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function dateOf(s){return new Date(s+'T00:00:00Z')}
function monthDate(s){return dateOf(s+'-01')}
function key(d){return d.toISOString().slice(0,7)}
function monthsOf(n){let e=dateOf(data.date);return Array.from({length:n},(_,i)=>key(new Date(Date.UTC(e.getUTCFullYear(),e.getUTCMonth()-n+i+1,1))))}
function records(months){let wanted=new Set(months);return Object.entries(data.daily).filter(([d])=>wanted.has(d.slice(0,7)))}
function count(el,n){if(reduced.matches){el.textContent=fmt.format(n);return}let start=performance.now(),old=Number(el.dataset.value||0);el.dataset.value=n;let stamp=Symbol();el._stamp=stamp;function step(t){if(el._stamp!==stamp)return;let f=Math.min(1,(t-start)/650),ease=1-Math.pow(1-f,3);el.textContent=fmt.format(Math.round(old+(n-old)*ease));if(f<1)requestAnimationFrame(step)}requestAnimationFrame(step)}
function render(){
 let monthKeys=monthsOf(period),focus=selected?[selected]:monthKeys,subset=records(focus),totals=Object.fromEntries(monthKeys.map(m=>[m,0]));
 for(const [d,n]of records(monthKeys))totals[d.slice(0,7)]+=n;
 count($('#total'),subset.reduce((s,[,n])=>s+n,0));count($('#days'),subset.filter(([,n])=>n>0).length);count($('#repos'),data.repos);
 $('#period-label').textContent=selected?monthName.format(monthDate(selected)):'Últimos '+period+' meses calendario';
 $('#selected-month').textContent=selected?monthName.format(monthDate(selected)):'Todos los meses';
 let peak=Math.max(1,...Object.values(totals));$('#scale').textContent='Máximo mensual: '+fmt.format(peak);
 const chart=$('#chart');chart.replaceChildren();
 monthKeys.forEach((m,i)=>{
  const btn=element('button','month');const n=totals[m];
  btn.type='button';btn.setAttribute('aria-pressed',String(selected===m));btn.setAttribute('aria-label',monthName.format(monthDate(m))+': '+n+' contribuciones');btn.title=monthName.format(monthDate(m))+': '+fmt.format(n)+' contribuciones';
  btn.style.setProperty('--share',n/peak);btn.style.setProperty('--delay',i*0.04+'s');
  btn.append(element('span','value',n?fmt.format(n):'0'),element('span','column'),element('span','label',shortMonth.format(monthDate(m)).replace('.','')));
  btn.addEventListener('click',()=>{selected=selected===m?null:m;render();chart.querySelectorAll('button')[i]?.focus()});
  chart.append(btn);
 });
 const activeMonth=selected||monthKeys[monthKeys.length-1];renderDays(activeMonth);renderLanguages();
 document.querySelectorAll('[data-period]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.period)===period)));
}
function renderDays(m){
 const d=monthDate(m),last=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate(),limit=data.date.slice(0,7)===m?Number(data.date.slice(-2)):last,rows=records([m]),max=Math.max(1,...rows.map(x=>x[1]));
 $('#daily-heading').textContent='Actividad diaria · '+monthName.format(d);$('#daily-sub').textContent='Toca o enfoca un día para conocer su actividad';
 $('#daily-count').textContent=fmt.format(rows.reduce((acc,[,n])=>acc+n,0))+' contribuciones';
 let cal=$('#calendar');cal.replaceChildren();$('#day-detail').textContent='';
 for(let day=1;day<=last;day++){
  const date=m+'-'+String(day).padStart(2,'0'),n=data.daily[date]||0,level=n===0?0:n/max<.34?1:n/max<.67?2:3;
  const b=element('button','day l'+level,day);b.type='button';b.style.setProperty('--delay',day*.013+'s');
  b.disabled=day>limit;
  b.title=day>limit?'Día futuro':date+': '+fmt.format(n)+' contribuciones';b.setAttribute('aria-label',b.title);
  b.addEventListener('click',()=>$('#day-detail').textContent=b.title);b.addEventListener('focus',()=>$('#day-detail').textContent=b.title);b.addEventListener('pointerenter',()=>$('#day-detail').textContent=b.title);cal.append(b);
 }
}
function renderLanguages(){
 const langs=Object.entries(data.languages).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])),total=langs.reduce((s,[,n])=>s+n,0);
 let start=0,stops=[];const list=$('#languages');list.replaceChildren();$('#lang-total').textContent=total;
 langs.forEach(([name,n],i)=>{const percent=total?n/total*100:0,end=start+percent,col=colors[i%colors.length];stops.push((selectedLanguage&&selectedLanguage!==name?'#392a50':col)+' '+start+'% '+end+'%');start=end;
  const b=element('button','lang');b.type='button';b.style.setProperty('--color',col);b.setAttribute('aria-pressed',String(selectedLanguage===name));b.append(element('i'),element('span','',name),element('strong','',fmt.format(percent.toFixed(1))+'%'));
  b.addEventListener('click',()=>{selectedLanguage=selectedLanguage===name?null:name;renderLanguages();list.querySelectorAll('button')[i]?.focus()});list.append(b)
 });
 $('#lang-total').textContent=selectedLanguage?(langs.find(([name])=>name===selectedLanguage)?.[1]??total):total;
 $('#donut').style.background=stops.length?'conic-gradient('+stops.join(',')+')':'var(--soft)';
 if(selectedLanguage){let entry=langs.find(([name])=>name===selectedLanguage);$('#lang-detail').textContent=entry?entry[0]+': '+entry[1]+' de '+total+' repositorios de código propio.':'Selecciona un lenguaje.'}
 else $('#lang-detail').textContent='Selecciona un lenguaje para ver su participación.';
}
document.querySelectorAll('[data-period]').forEach(b=>b.addEventListener('click',()=>{period=Number(b.dataset.period);selected=null;if(data)render()}));
$('#reset').addEventListener('click',()=>{period=12;selected=null;selectedLanguage=null;if(data)render()});
const pref=localStorage.getItem('ol-theme')||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark');
function theme(v){document.documentElement.dataset.theme=v;$('#theme').textContent=v==='dark'?'☀':'☾';localStorage.setItem('ol-theme',v)}
theme(pref);$('#theme').addEventListener('click',()=>theme(document.documentElement.dataset.theme==='dark'?'light':'dark'));
function show(d){data=d;$('#date').textContent='Datos al '+new Intl.DateTimeFormat('es-BO',{dateStyle:'medium',timeZone:'UTC'}).format(dateOf(d.date));render()}
async function start(){
 try{let r=await fetch('data.json');if(!r.ok)throw Error('datos locales');show(await r.json())}catch(e){$('#date').textContent='No se pudieron cargar los datos locales.'}
 // Read latest data committed by the weekly action, even if Pages has not rebuilt.
 try{let r=await fetch('https://raw.githubusercontent.com/OscarLuisLujan/OscarLuisLujan/main/docs/data.json',{cache:'no-cache'});if(!r.ok)throw Error('datos remotos');let latest=await r.json();if(!data||latest.date>=data.date)show(latest)}catch(e){if(!data)$('#date').textContent='No se pudo cargar la actividad. Visita el perfil de GitHub.'}
}
start();
