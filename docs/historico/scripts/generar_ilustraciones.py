"""Reproduce el corpus de 50 ilustraciones originales, deterministas y sin uso de internet."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json,math,random,textwrap,colorsys
BASE=Path(__file__).resolve().parents[1]
MAN=BASE/'corpus'/'imagenes.json'
OUT=BASE/'corpus'/'imagenes'
W,H=1200,760
COLORS=[('#0B173B','#2979E0','#F9B64C','#EAF4FF'),('#172A25','#159A72','#EE8F66','#F0FFF7'),('#321842','#8A52BE','#F9C26D','#FBF4FF'),('#39241A','#C66B37','#5F89D7','#FFF8EC'),('#192B40','#1E9AAB','#EE7395','#E9FAFE'),('#321E32','#C95485','#60B9AC','#FFF1F6'),('#213227','#76A640','#F2B841','#F5FBEA'),('#2F263C','#6B6CC6','#E9A764','#F3F2FF'),('#2F3138','#5AA0E0','#FFAD68','#F4F9FC'),('#362B20','#B7883E','#5D927B','#FFF9ED')]
FONT_REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if not Path(FONT_REG).exists(): FONT_REG='/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf';FONT_BOLD=FONT_REG

def font(size,bold=False):return ImageFont.truetype(FONT_BOLD if bold else FONT_REG,size)
def box(d,x,y,w,h,fill,outline=None,r=22,width=3):d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill,outline=outline,width=width)
def lines(text,width=30):return textwrap.wrap(text,width=width,break_long_words=False,break_on_hyphens=False)
def txt(d,p,s,fill,size=24,bold=False,anchor=None):d.text(p,s,font=font(size,bold),fill=fill,anchor=anchor)
def center(d,x,y,t,c,size=23,bold=True):
    for n,ln in enumerate(lines(t,31)):
        txt(d,(x,y+n*(size+5)),ln,c,size,bold,anchor='mm')
def connector(d,pts,col,width=7):d.line(pts,fill=col,width=width,joint='curve')
def arrow(d,x,y,dir,col):
    if dir=='r':poly=[(x-13,y-9),(x+13,y),(x-13,y+9)]
    elif dir=='d':poly=[(x-9,y-13),(x,y+13),(x+9,y-13)]
    else:poly=[(x+13,y-9),(x-13,y),(x+13,y+9)]
    d.polygon(poly,fill=col)
def icon(d,x,y,typ,size,ink,accent):
    r=size/2
    if typ=='document':
        box(d,x-r*.65,y-r*.85,r*1.3,r*1.7,ink,None,8)
        for k in range(3):d.line((x-r*.4,y-r*.38+k*16,x+r*.4,y-r*.38+k*16),fill=accent,width=6)
    elif typ=='person':
        d.ellipse((x-r*.36,y-r*.80,x+r*.36,y-r*.08),fill=ink)
        d.arc((x-r*.78,y-r*.1,x+r*.78,y+r*1.1),180,360,fill=ink,width=15)
    elif typ=='clock':
        d.ellipse((x-r*.8,y-r*.8,x+r*.8,y+r*.8),outline=ink,width=10)
        d.line((x,y,x,y-r*.45),fill=ink,width=8);d.line((x,y,x+r*.4,y+r*.24),fill=ink,width=8)
    elif typ=='book':
        d.polygon([(x,y-r*.65),(x-r*.8,y-r*.5),(x-r*.8,y+r*.62),(x,y+r*.7)],fill=ink)
        d.polygon([(x,y-r*.65),(x+r*.8,y-r*.5),(x+r*.8,y+r*.62),(x,y+r*.7)],fill=accent)
        d.line((x,y-r*.6,x,y+r*.67),fill='white',width=5)
    elif typ=='chart':
        for k,h in enumerate([.35,.65,.9]):d.rectangle((x-r*.8+k*r*.5,y+r*.8-r*h,x-r*.5+k*r*.5,y+r*.8),fill=ink if k!=1 else accent)
    elif typ=='calendar':
        box(d,x-r*.85,y-r*.65,r*1.7,r*1.5,'white',ink,7,8);d.rectangle((x-r*.84,y-r*.64,x+r*.83,y-r*.27),fill=accent)
        for u in range(3):
            for v in range(2):d.ellipse((x-r*.43+u*r*.38,y-r*.02+v*r*.34,x-r*.3+u*r*.38,y+r*.11+v*r*.34),fill=ink)
    elif typ=='cap':
        d.polygon([(x-r,y-r*.16),(x,y-r*.68),(x+r,y-r*.16),(x,y+r*.3)],fill=ink)
        d.polygon([(x-r*.5,y+r*.14),(x+r*.5,y+r*.14),(x+r*.3,y+r*.58),(x-r*.3,y+r*.58)],fill=accent)
    elif typ=='network':
        for px,py in [(x,y-r*.58),(x-r*.67,y+r*.49),(x+r*.67,y+r*.49)]:d.line((x,y,px,py),fill=ink,width=10);d.ellipse((px-15,py-15,px+15,py+15),fill=accent)
    elif typ=='shield':
        d.polygon([(x,y-r),(x+r*.72,y-r*.5),(x+r*.58,y+r*.56),(x,y+r),(x-r*.58,y+r*.56),(x-r*.72,y-r*.5)],fill=ink)
        d.line((x-r*.3,y,x-r*.02,y+r*.26,x+r*.4,y-r*.32),fill=accent,width=8)
    else:
        d.ellipse((x-r*.7,y-r*.7,x+r*.7,y+r*.7),fill=ink)
        txt(d,(x,y),str(typ)[0].upper(),accent,40,True,'mm')

subjects=[('Evaluación académica','chart',['Criterios','Evidencias','Calificación','Revisión']),('Permanencia estudiantil','shield',['Seguimiento','Apoyo','Acompañamiento','Continuidad']),('Matrícula universitaria','document',['Admisión','Documentos','Validación','Registro']),('Derechos y deberes','network',['Respeto','Participación','Compromisos','Convivencia']),('Convivencia universitaria','person',['Diálogo','Acuerdos','Mediación','Bienestar']),('Evaluación académica','chart',['Rúbrica','Actividades','Valoración','Retroalimentación']),('Permanencia estudiantil','shield',['Alertas','Tutorías','Plan de apoyo','Revisión']),('Matrícula y reingreso','calendar',['Solicitud','Verificación','Resultado','Inscripción']),('Derechos y deberes','network',['Expresión','Responsabilidad','Respeto','Cuidado']),('Convivencia universitaria','person',['Escucha','Mediación','Acuerdos','Seguimiento'])]

def data_for(r,i):
    desc=r['descripcion'].split('representación visual de ')[-1].strip().rstrip('.')
    key=desc.lower()
    if 'matrícul' in key: return ('Matrícula inicial','document',['Admisión','Identidad','Estudios previos','Registro'])
    if 'cancelación' in key:return ('Cancelación de asignaturas','calendar',['Solicitud','Asignatura','Revisión','Respuesta'])
    if 'homolog' in key:return ('Homologación académica','book',['Estudios previos','Contenidos','Créditos','Decisión'])
    if 'calific' in key or 'evaluaci' in key:return ('Evaluación y calificaciones','chart',['Actividad','Criterios','Nota','Revisión'])
    if 'certificad' in key:return ('Certificados académicos','document',['Solicitud','Identidad','Verificación','Emisión'])
    if 'bienestar' in key:return ('Bienestar estudiantil','person',['Orientación','Cultura','Apoyo','Participación'])
    if 'plan de estudios' in key:return ('Plan curricular','book',['Semestre 1','Asignaturas','Créditos','Prerrequisitos'])
    if 'administración' in key:return ('Administración','network',['Organización','Procesos','Gestión','Resultados'])
    if 'matemátic' in key:return ('Matemáticas','chart',['Álgebra','Cálculo','Modelos','Análisis'])
    if 'diseño' in key:return ('Diseño','document',['Explorar','Bocetar','Prototipo','Evaluar'])
    if 'industrial' in key:return ('Ingeniería industrial','network',['Procesos','Calidad','Logística','Mejora'])
    return subjects[i%10]

def layout(d,i,title,labels,iconid,palette):
    dark,primary,secondary,pale=palette
    mode=i%15
    rng=random.Random(i*191+37)
    if mode==0: # horizontal lanes
        for j,x in enumerate([74,353,631,908]):
            box(d,x,290,210,195,pale,primary if j==0 else None,18)
            icon(d,x+105,358,iconid,70,dark,secondary)
            center(d,x+105,445,labels[j],dark,20)
            if j<3:connector(d,[x+213,391,x+264,391],primary);arrow(d,x+263,391,'r',primary)
    elif mode==1: # radial map
        pts=[(600,240),(920,380),(600,555),(280,380)]
        for x,y in pts:connector(d,[600,391,x,y],primary,5)
        d.ellipse((492,284,708,500),fill=primary)
        icon(d,600,385,iconid,102,'white',secondary)
        for j,(x,y) in enumerate(pts):
            d.ellipse((x-94,y-59,x+94,y+59),fill=pale,outline=primary,width=5)
            center(d,x,y,labels[j],dark,17)
    elif mode==2: # vertical steps
        for j in range(4):
            x=125+j*245;y=270+j*65
            box(d,x,y,206,125,pale,primary if j%2==0 else secondary,20,4)
            txt(d,(x+23,y+23),f'{j+1:02}',primary,36,True)
            txt(d,(x+20,y+85),labels[j][:20],dark,17,True)
            if j<3:connector(d,[x+206,y+70,x+234,y+70,x+234,y+135],primary,5);arrow(d,x+234,y+135,'d',primary)
    elif mode==3: # comparison four quadrants
        for j in range(4):
            x=100+(j%2)*520;y=245+(j//2)*208
            box(d,x,y,470,175,pale,None,28)
            d.ellipse((x+24,y+25,x+139,y+140),fill=primary if j%2==0 else secondary)
            icon(d,x+82,y+83,['book','document','person','clock'][j],58,'white',pale)
            txt(d,(x+155,y+55),labels[j][:27],dark,22,True)
            txt(d,(x+155,y+99),'Universidad Nova',primary,17)
    elif mode==4: # concentric circles
        for j in range(4,0,-1):
            radius=70+j*61;d.ellipse((600-radius,416-radius,600+radius,416+radius),outline=primary if j%2 else secondary,width=11)
        icon(d,600,412,iconid,126,dark,secondary)
        for j,(x,y) in enumerate([(600,160),(960,410),(600,675),(235,410)]):
            box(d,x-105,y-26,210,52,pale,None,15);center(d,x,y,labels[j],dark,18)
    elif mode==5: # vertical process blocks
        for j in range(4):
            x=140+(j%2)*510;y=230+j*120
            box(d,x,y,380,95,primary if j%2==0 else pale,None,20)
            icon(d,x+70,y+48,['document','clock','shield','cap'][j],53,'white' if j%2==0 else dark,secondary)
            txt(d,(x+119,y+38),labels[j][:26],'white' if j%2==0 else dark,22,True)
            if j<3:connector(d,[x+190,y+97,600,y+120],secondary,5)
    elif mode==6: # horizontal timeline
        connector(d,[105,425,1100,425],primary,14)
        for j,x in enumerate([155,455,745,1045]):
            d.ellipse((x-27,398,x+27,452),fill=secondary if j%2 else primary,outline='white',width=7)
            box(d,x-115,250 if j%2==0 else 497,230,108,pale,None,19)
            center(d,x,308 if j%2==0 else 555,labels[j],dark,20)
    elif mode==7: # dashboard of varied bars
        box(d,92,238,660,360,pale,None,25)
        for j in range(4):
            d.rectangle((155+j*145,535-(j*37+110),240+j*145,535),fill=primary if j%2==0 else secondary)
            txt(d,(172+j*145,553),str(j+1),dark,19,True)
        box(d,787,238,326,360,'white',primary,25)
        icon(d,949,330,iconid,135,dark,secondary)
        for j in range(4):txt(d,(816,419+j*38),'• '+labels[j],dark,18)
    elif mode==8: # branches tree
        box(d,465,249,275,94,primary,None,19);center(d,601,297,title,'white',20)
        connector(d,[600,343,600,400,215,400,980,400],secondary,7)
        for j,x in enumerate([165,445,738,1025]):
            connector(d,[x,400,x,470],secondary,5);arrow(d,x,470,'d',secondary)
            box(d,x-112,483,224,108,pale,None,14);center(d,x,539,labels[j],dark,19)
    elif mode==9: # pathway with side panels
        d.polygon([(95,570),(295,265),(470,340),(690,253),(1094,535),(1000,631),(675,378),(436,465),(318,385),(213,627)],fill=pale)
        for j,(x,y) in enumerate([(219,478),(448,403),(669,341),(927,495)]):
            d.ellipse((x-46,y-46,x+46,y+46),fill=primary if j%2==0 else secondary)
            txt(d,(x,y),str(j+1),'white',31,True,'mm')
            txt(d,(x-79,y+73),labels[j][:19],dark,18,True)
    elif mode==10: # grid content with line icons
        for j in range(4):
            x=100+(j%2)*500;y=240+(j//2)*211
            box(d,x,y,450,184,'white',primary if j==i%4 else None,12)
            icon(d,x+107,y+90,['document','chart','network','calendar'][j],99,primary,secondary)
            txt(d,(x+183,y+73),labels[j][:19],dark,20,True)
    elif mode==11: # progress rings distinct
        for j in range(4):
            x=170+286*j;y=395
            d.ellipse((x-108,y-108,x+108,y+108),fill=pale)
            d.arc((x-98,y-98,x+98,y+98),-90,-90+(j+1)*72,fill=secondary if j%2 else primary,width=27)
            icon(d,x,y,iconid,86,dark,secondary)
            center(d,x,550,labels[j],dark,17)
    elif mode==12: # staggered notebook cards
        for j in range(4):
            x=90+j*247;y=245+int(50*math.sin(j*1.7))
            box(d,x,y,225,338,pale,primary if j==i%4 else None,22,5)
            d.rectangle((x+0,y+0,x+225,y+45),fill=primary if j%2==0 else secondary)
            icon(d,x+110,y+153,['person','document','clock','cap'][j],113,dark,secondary)
            center(d,x+110,y+265,labels[j],dark,17)
    elif mode==13: # stepped horizontal pentagon chevrons
        for j in range(4):
            x=89+j*261;y=310
            d.polygon([(x,y),(x+197,y),(x+245,y+83),(x+197,y+166),(x,y+166),(x+44,y+83)],fill=primary if j%2==0 else secondary)
            icon(d,x+122,y+64,['book','calendar','shield','document'][j],75,'white',pale)
            center(d,x+122,y+138,labels[j],'white',16)
    else: # academic illustrated schedule / matrix
        box(d,100,235,1000,375,'white',primary,18,4)
        for j in range(5):
            y=235+j*75;d.line((100,y,1100,y),fill=primary if j==0 else '#D9E5EC',width=4)
        for j,x in enumerate([100,340,600,850,1100]):d.line((x,235,x,610),fill='#D9E5EC',width=4)
        for j in range(4):
            txt(d,(132,331+75*j),str(j+1),primary,20,True)
            txt(d,(360,331+75*j),labels[j][:17],dark,18)
            txt(d,(878,331+75*j),['Vigente','Revisar','Aprobado','Activo'][j],dark,18)

def generate():
    entries=json.loads(MAN.read_text(encoding='utf-8'))
    for i,r in enumerate(entries):
        palette=COLORS[(i*7+i//11)%len(COLORS)]
        dark,primary,secondary,pale=palette
        title,ic,labs=data_for(r,i)
        img=Image.new('RGB',(W,H),palette[3]);d=ImageDraw.Draw(img)
        # varied geometric background, accents and patterns
        for j in range(8):
            rand=random.Random(i*999+j*57)
            x=rand.randrange(-170,1150);y=rand.randrange(-160,740);r0=rand.randrange(35,180)
            if j%3==0:d.ellipse((x,y,x+r0,y+r0),outline=secondary,width=2)
            elif j%3==1:d.rounded_rectangle((x,y,x+r0,y+r0//2),radius=15,outline=primary,width=2)
        d.rectangle((0,0,W,165),fill=dark)
        txt(d,(65,35),'UNIVERSIDAD NOVA',secondary,22,True)
        txt(d,(65,78),title,'white',36,True)
        txt(d,(990,45),r['id'],'white',23,True)
        txt(d,(65,177),f'RECURSO VISUAL • {r["tipo"].replace("_"," ").upper()}',primary,15,True)
        layout(d,i,title,labs,ic,palette)
        d.rectangle((0,700,1200,760),fill=dark)
        txt(d,(65,716),f'RELACIONADO CON {r["documento_id"]}  ·  PROTOTIPO ACADÉMICO FICTICIO','white',17)
        img.save(OUT/(r['id']+'.png'),optimize=True)
        r['nombre']=f'{title} — visual {i+1:02}'
        r['descripcion']=f'{title}: {r["tipo"].replace("_"," ")} con los elementos {", ".join(labs).lower()}. Material original de Universidad Nova.'
        r['etiquetas']=['universidad nova',r['tipo'],title.lower(),*[x.lower() for x in labs[:2]]]
        r['metadata']={'ancho':W,'alto':H}
    MAN.write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(entries)} imágenes PNG y manifest regenerados')
if __name__=='__main__':generate()
