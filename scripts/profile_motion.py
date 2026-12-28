"""Build raster card accents and a seamless icon carousel from the profile's own assets.
No generated AI artwork; card text and links remain native GitHub Markdown.
Requires Pillow, Inkscape and Inter regular/bold (see constants).
Run from the repository root: python scripts/profile_motion.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io, math, shutil, subprocess, tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'motion'
OUT.mkdir(parents=True, exist_ok=True)
FONTS = Path('/usr/share/fonts/truetype/artifacts/inter')
def font(size, bold=False):
    filename = 'Inter_700Bold.ttf' if bold else 'Inter_400Regular.ttf'
    try: return ImageFont.truetype(str(FONTS / filename), size)
    except OSError: return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)

# A shared radial/track pattern ties the accents to the original violet banner.
BANDS = [
    ('lasin', 'Plataforma académica · Equipo', '#380A85', '#BFA6F7', 'a'),
    ('conecta', 'Marketplace turístico · MVP', '#075B63', '#A4E8E5', 'b'),
    ('ia', 'IA aplicada · Trabajo colaborativo', '#75285D', '#F8BBD9', 'c'),
    ('tutorias', 'API REST · Prototipo', '#34428B', '#B8CCFF', 'd'),
    ('numericos', 'Simulación · Proyecto académico', '#814417', '#F8D7A1', 'e'),
    ('frontend', 'Interfaces web', '#380A85', '#CEBBFF', 'a'),
    ('backend', 'Servicios y arquitectura', '#34428B', '#BDD0FF', 'd'),
    ('data', 'Persistencia e infraestructura', '#075B63', '#ACE6DD', 'b'),
    ('analytics', 'Experimentación académica', '#75285D', '#F8BBDD', 'c'),
]

def band_frame(label, color, accent, phase, wide=False):
    w, h = (850 if wide else 420), 58
    frame = Image.new('RGB', (w, h), color)
    d = ImageDraw.Draw(frame)
    cx, cy = w - 38, 29
    # Quiet ring and looping tracer: always isolates movement from the text.
    d.ellipse((cx-20, cy-20, cx+20, cy+20), outline=accent, width=1)
    d.ellipse((cx-14, cy-14, cx+14, cy+14), outline=accent, width=1)
    angle = phase*360
    d.arc((cx-20, cy-20, cx+20, cy+20), angle, angle+70, fill='white', width=3)
    dot_x = cx + 14*math.cos(phase*2*math.pi)
    dot_y = cy + 14*math.sin(phase*2*math.pi)
    d.ellipse((dot_x-2.5,dot_y-2.5,dot_x+2.5,dot_y+2.5), fill='white')
    f = font(18, True)
    while d.textlength(label, font=f) > w-90:
        f = font(f.size-1, True)
    d.text((16, 29), label, fill='white', font=f, anchor='lm')
    # A small solid bottom edge accent gives a strong hierarchy without filling the body.
    d.rectangle((0,h-3,w,h-1), fill=accent)
    return frame

def band_assets():
    for i,(name,label,color,accent,_) in enumerate(BANDS):
        frames = [band_frame(label,color,accent, (j/24+i*.11)%1, name=='numericos') for j in range(24)]
        frames[0].save(OUT/f'{name}.png', optimize=True)
        frames[0].save(OUT/f'{name}.gif',save_all=True,append_images=frames[1:],duration=125,loop=0,optimize=True)

ICONS = [
    ('vue','Vue 3'), ('typescript','TypeScript'), ('javascript','JavaScript'),
    ('react','React'), ('angular','Angular'), ('html','HTML5'), ('css','CSS3'),('vite','Vite'),
    ('python','Python'),('fastapi','FastAPI'),('node','Node.js'),('express','Express'),
    ('php','PHP'),('laravel','Laravel'),('flask','Flask'),('java','Java'),
    ('postgresql','PostgreSQL'),('mysql','MySQL'),('docker','Docker'),('git','Git'),
    ('github','GitHub'),('actions','Actions'),('tensorflow','TensorFlow'),('opencv','OpenCV'),('sklearn','scikit-learn')
]
def raster_icon(name, tmp):
    src = ROOT/'assets'/'icons'/f'{name}.svg'
    dest = tmp/f'{name}.png'
    subprocess.run(['inkscape',str(src),'--export-type=png',f'--export-filename={dest}','--export-width=96','--export-height=96'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    with Image.open(dest) as img: return img.convert('RGBA').resize((52,52),Image.Resampling.LANCZOS)

def carousel():
    """Four readable carousel panels, with continuous wraparound and eased slides."""
    w,h=900,128
    bg,line,text='#F0E9FC','#D7C5F4','#380A85'
    groups=[('Frontend & UI/UX',ICONS[:8]),('Backend & APIs',ICONS[8:16]),
            ('Infraestructura & datos',ICONS[16:22]),('IA & analítica',ICONS[22:])]
    pages=[]
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        for group,items in groups:
            panel=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(panel)
            d.text((18,10),group,font=font(14,True),fill=text)
            slot=104
            for i,(key,label) in enumerate(items):
                x=(w-len(items)*slot)//2+i*slot
                logo=raster_icon(key,tmp)
                panel.paste(logo,(x+(slot-52)//2,32),logo)
                d.text((x+slot//2,93),label,font=font(13,True),fill=text,anchor='mt')
            pages.append(panel)
    def finish(frame,active):
        d=ImageDraw.Draw(frame)
        d.line((0,0,w,0),fill=line,width=2)
        d.line((0,h-1,w,h-1),fill=line,width=2)
        for j in range(4):
            x=w-82+j*17
            d.ellipse((x,12,x+7,19),fill=text if j==active else '#BB9CE5')
        return frame
    static=finish(pages[0].copy(),0)
    static.save(OUT/'carousel.png',optimize=True)
    frames=[]; durations=[]
    for i,page in enumerate(pages):
        frames.append(finish(page.copy(),i)); durations.append(1600)
        nxt=pages[(i+1)%4]
        for j in range(1,11):
            t=j/11
            offset=round(w*(t*t*(3-2*t)))
            frame=Image.new('RGB',(w,h),bg)
            frame.paste(page,(-offset,0)); frame.paste(nxt,(w-offset,0))
            frames.append(finish(frame,(i+1)%4 if offset>w/2 else i)); durations.append(65)
    static=frames[0]
    static.save(OUT/'carousel.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True)

if __name__=='__main__':
    band_assets()
    carousel()
    print('Assets generated:',OUT)
