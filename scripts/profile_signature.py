#!/usr/bin/env python3
"""Rebuild the Código y Datos profile's raster motion assets.
Requires Pillow, Inkscape and Inter fonts (set INTER_FONT_DIR; DejaVu fallback).
Only visual headers and moving logo rails are raster; project facts and links stay in Markdown.
The profile banner is authored directly as assets/codigo/signature.svg.
"""
import os,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
OUT=ASSETS/'codigo'
OUT.mkdir(parents=True,exist_ok=True)
FONTS=Path(os.environ.get('INTER_FONT_DIR','/usr/share/fonts/truetype/artifacts/inter'))
def font(size,bold=False):
    try:return ImageFont.truetype(str(FONTS/('Inter_700Bold.ttf' if bold else 'Inter_400Regular.ttf')),size)
    except OSError:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)

def header(p, idx, width, status, color):
    height=33
    def frame(show):
        im=Image.new('RGB',(width,height),'#211831'); d=ImageDraw.Draw(im)
        for j,c in enumerate(['#7C3AED','#A78BFA','#D4B5FF']):
            x=16+j*13; d.ellipse((x-4,12,x+4,20),fill=c)
        f=font(13 if width<500 else 14); rf=font(11 if width<500 else 13,True)
        d.text((57,17),p,font=f,fill='#E3D8F3',anchor='lm')
        d.text((width-12,17),status,font=rf,fill=color,anchor='rm')
        x=57+int(d.textlength(p,font=f))+6
        if show and x+4<width-18-d.textlength(status,font=rf): d.rectangle((x,10,x+2,23),fill=color)
        d.rectangle((0,31,width,32),fill='#49375F')
        return im
    a,b=frame(True),frame(False)
    g=OUT/f'bar-{idx}.gif'; s=OUT/f'bar-{idx}.png'
    a.save(s,optimize=True); a.save(g,save_all=True,append_images=[b],duration=[850,670],loop=0,optimize=True)
    return g,s

def raster(k,folder,size=48):
 p=ASSETS/'icons'/f'{k}.svg'
 if not p.exists():p=ASSETS/'icons'/'lucide'/f'{k}.svg'
 src=p.read_text()
 if 'prefers-color-scheme:dark' in src:
  src=src.replace('fill="#380A85"','fill="#A47AF0"').replace('stroke="#380A85"','stroke="#A47AF0"').replace('stop-color="#380A85"','stop-color="#9468DC"')
 src=src.replace('stroke="currentColor"','stroke="#B99AF7"')
 path=Path(folder)/f'{k}.svg';out=Path(folder)/f'{k}.png';path.write_text(src)
 subprocess.run(['inkscape',str(path),'--export-filename='+str(out),'--export-width='+str(size*2),'--export-height='+str(size*2)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 with Image.open(out) as f:return f.convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)

lanes=[
 ('Frontend & UI/UX','Interfaces web y experiencia de usuario',['vue','typescript','javascript','react','angular','html','css','vite'],['Vue 3','TypeScript','JavaScript','React','Angular','HTML5','CSS3','Vite'],'Pinia · CoreUI · Diseño responsive'),
 ('Backend & APIs','Servicios, lógica y arquitectura',['python','fastapi','node','express','php','laravel','flask','java'],['Python','FastAPI','Node.js','Express','PHP','Laravel','Flask','Java'],'REST · MVC · JWT · Integración de servicios'),
 ('Datos & Business Intelligence','Bases de datos, análisis y visualización',['postgresql','mysql','database','database-zap','workflow','chart-no-axes-combined'],['PostgreSQL','MySQL','SQL','NoSQL','ETL','Power BI'],'Oracle · SQL Server · Bases relacionales y no relacionales · ETL · Power BI'),
 ('Infraestructura & DevOps','Contenedores y control de versiones',['docker','git','github','actions'],['Docker','Git','GitHub','GitHub Actions'],'Docker Hub · Portainer · Automatización'),
 ('IA & analítica','Experimentación y análisis de imágenes',['python','tensorflow','opencv','sklearn'],['Python','TensorFlow','OpenCV','scikit-learn'],'NumPy · pandas · Clasificación · Regresión')]

if __name__=='__main__':
    project_bars=[
        ('MVP-frontend + MVP-backend',900,'Marketplace turístico · MVP','#C5ACFF'),
        ('CarolinaCh007/lasinp',420,'EQUIPO','#A78BFA'),
        ('ProyectoFinal---IA',420,'IA','#D4B7F9'),
        ('Proyecto-Backend-tutorias',420,'API REST','#9B7FE0'),
        ('Proyecto-Final',420,'DEMO','#E0CCFF')
    ]
    for i,(path,width,status,color) in enumerate(project_bars):
        header(path,i,width,status,color)
    with tempfile.TemporaryDirectory() as t:
     cache={k:raster(k,t,44) for k in sorted({k for _,_,keys,_,_ in lanes for k in keys})}
     for i,(title,description,keys,names,extra) in enumerate(lanes):
      W,H,slot=610,87,90
      bg='#171122';fill='#C9B2FA'
      # Repeat track at least twice so every item passes through the viewport without jumps.
      pattern=Image.new('RGB',(slot*len(keys),H),bg); d=ImageDraw.Draw(pattern)
      for j,(key,name) in enumerate(zip(keys,names)):
       x=j*slot
       pattern.paste(cache[key],(x+(slot-44)//2,7),cache[key])
       d.text((x+slot//2,63),name,font=font(10,True),fill=fill,anchor='mt')
       d.ellipse((x+slot//2-1.5,80,x+slot//2+1.5,83),fill='#7451AC')
      extended=Image.new('RGB',(pattern.width+W+slot,H),bg)
      for x in range(0,extended.width,pattern.width): extended.paste(pattern,(x,0))
      alpha=Image.new('RGBA',(W,H),(0,0,0,0));a=ImageDraw.Draw(alpha);rgb=(23,17,34)
      for j in range(25):
       op=int(255*(1-j/25)**2)
       for x in (j,W-1-j):a.line((x,0,x,H-1),fill=(*rgb,op))
      def frame(x):
       f=extended.crop((x,0,x+W,H)).convert('RGBA');f=Image.alpha_composite(f,alpha).convert('RGB')
       return f
      offsets=list(range(0,pattern.width,10))
      if i%2:offsets=[(-x)%pattern.width for x in offsets]
      frames=[frame(x) for x in offsets]
      frames[0].save(OUT/f'lane-{i}.png',optimize=True)
      # Quantize with a common palette; 72 frames max and 100 px/s.
      pal=pattern.quantize(colors=96,method=Image.Quantize.MEDIANCUT)
      frames=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
      frames[0].save(OUT/f'lane-{i}.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True)
