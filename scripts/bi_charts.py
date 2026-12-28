"""Generate animated chart graphics for the native profile README.

The data are supplied by dashboard.py; no synthetic statistics.
All colors, graphics and animation are authored in this script.
"""
import calendar
import collections
import datetime as dt
import math
from xml.sax.saxutils import escape

COLORS=('#7C3AED','#A78BFA','#C4B5FD','#5B21B6','#D8B4FE','#9365C8','#6D28D9')
MONTHS=('Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic')
STYLE='''<style>
text{font-family:Arial,Helvetica,sans-serif;fill:#c4c2cf}.strong{fill:#f4efff;font-weight:bold}.muted{fill:#a6a0b4}.panel{fill:#121019;stroke:#393244}.grid{stroke:#393244}.bar{fill:#8b5cf6}.bar{transform-origin:center bottom;transform-box:fill-box;animation:grow .85s cubic-bezier(.16,1,.3,1) both}.value{fill:#cdb5ff;font-weight:bold;animation:fade .85s ease both}.segment{animation:fade 1.1s ease both}.cell{animation:fade .6s ease both}.future{opacity:.35}
@keyframes grow{from{transform:scaleY(.02)}to{transform:scaleY(1)}}@keyframes fade{from{opacity:0}to{opacity:1}}
@media(prefers-color-scheme:light){.panel{fill:#faf8ff;stroke:#d6c9e9}.grid{stroke:#d6c9e9}text{fill:#4d4563}.strong{fill:#2b174c}.muted{fill:#655a76}.value{fill:#5821a6}}
@media(prefers-reduced-motion:reduce){.bar,.value,.segment,.cell{animation:none!important}}
</style>'''
def start(w,h,title):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>',STYLE,f'<rect class="panel" x=".5" y=".5" width="{w-1}" height="{h-1}" rx="9"/>']
def finish(out):return '\n'.join(out+['</svg>'])+'\n'
def monthly(data):
 end=dt.date.fromisoformat(data['date'])
 months=[((end.year*12+end.month-1-i)//12,(end.year*12+end.month-1-i)%12+1) for i in range(11,-1,-1)]
 counts=collections.Counter()
 for day,n in data['daily'].items():
  d=dt.date.fromisoformat(day);counts[d.year,d.month]+=n
 vals=[counts[m] for m in months];peak=max(1,*vals)
 w,h=600,245;left,right,base=40,581,207;step=(right-left)/12;chart_h=150
 out=start(w,h,'Contribuciones mensuales reales de GitHub')
 for val in (0,round(peak/2),peak):
  y=base-val/peak*chart_h
  out.append(f'<path class="grid" stroke-dasharray="3 4" d="M{left} {y:.1f}H{right}"/><text x="{left-7}" y="{y+4:.1f}" text-anchor="end" font-size="10">{val}</text>')
 for i,(m,v) in enumerate(zip(months,vals)):
  x=left+i*step+step/2;hh=max(2,v/peak*chart_h)
  out.append(f'<rect class="bar" x="{x-14:.1f}" y="{base-hh:.1f}" width="28" height="{hh:.1f}" rx="3" style="animation-delay:{i*.045:.2f}s"><title>{MONTHS[m[1]-1]} {m[0]}: {v} contribuciones</title></rect>')
  if v:out.append(f'<text class="value" x="{x:.1f}" y="{base-hh-6:.1f}" text-anchor="middle" font-size="11">{v}</text>')
  out.append(f'<text x="{x:.1f}" y="{base+17}" text-anchor="middle" font-size="10">{MONTHS[m[1]-1]}</text>')
 out.append('<text x="16" y="20" class="muted" font-size="11">Últimos 12 meses calendario</text>')
 return finish(out)
def languages(data):
 values=sorted(data['languages'].items(),key=lambda p:(-p[1],p[0]));total=sum(n for _,n in values)
 w,h=400,max(245,60+25*len(values));out=start(w,h,'Distribución de lenguaje principal por repositorio propio de código')
 cx,cy,r=80,h/2,59; circumference=2*math.pi*r;progress=0
 out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#423653" stroke-width="27"/>')
 for i,(name,n) in enumerate(values):
  fraction=n/total if total else 0; length=fraction*circumference;color=COLORS[i%len(COLORS)]
  out.append(f'<circle class="segment" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="27" stroke-dasharray="{length:.3f} {max(0,circumference-length):.3f}" stroke-dashoffset="{-progress*circumference:.3f}" transform="rotate(-90 {cx} {cy})" style="animation-delay:{i*.10:.2f}s"><title>{escape(name)}: {n} repositorios</title></circle>');progress+=fraction
  y=48+i*28
  out.append(f'<rect x="169" y="{y-10}" width="10" height="10" rx="2" fill="{color}"/><text x="186" y="{y}" font-size="13">{escape(name)}</text><text class="value" x="381" y="{y}" font-size="13" text-anchor="end">{100*fraction:.1f}%</text>')
 out.append(f'<text class="strong" x="{cx}" y="{cy-2}" font-size="27" text-anchor="middle">{total}</text><text class="muted" x="{cx}" y="{cy+15}" font-size="11" text-anchor="middle">repositorios</text>')
 out.append('<text x="16" y="18" class="muted" font-size="11">Repositorios de código propio</text>')
 return finish(out)
def calendar_chart(data):
 end=dt.date.fromisoformat(data['date']);n=calendar.monthrange(end.year,end.month)[1];w,h=920,132
 out=start(w,h,'Actividad diaria del mes de '+MONTHS[end.month-1]+' '+str(end.year))
 values=[data['daily'].get(end.replace(day=i).isoformat(),0) for i in range(1,n+1)];peak=max(1,*values)
 out.append(f'<text class="muted" x="13" y="19" font-size="12">{MONTHS[end.month-1]} {end.year} · {sum(values)} contribuciones</text>')
 for i,val in enumerate(values):
  x=13+i%16*56;y=31+i//16*32;future=i+1>end.day
  col='#211831' if val==0 else '#5B21B6' if val/peak<.35 else '#9F7AEA' if val/peak<.70 else '#C4B5FD'
  txt='#fff' if val/peak<.35 else '#1d0b3c'
  cls='cell future' if future else 'cell'
  out.append(f'<g class="{cls}" style="animation-delay:{i*.02:.2f}s"><title>{i+1} · {"Día futuro" if future else str(val)+" contribuciones"}</title><rect x="{x}" y="{y}" width="50" height="26" rx="4" fill="{col}" stroke="#55416f"/><text x="{x+25}" y="{y+17}" font-size="12" text-anchor="middle" style="fill:{txt}">{i+1}</text></g>')
 return finish(out)
def write_charts(data,root):
 output=root/'assets';output.mkdir(exist_ok=True)
 for name,fn in [('bi-monthly',monthly),('bi-languages',languages),('bi-calendar',calendar_chart)]:
  (output/(name+'.svg')).write_text(fn(data),encoding='utf-8')
