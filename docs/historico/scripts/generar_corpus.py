"""Genera un corpus DEMOSTRATIVO FICTICIO de 100 textos y 50 ilustraciones originales.
NO representa reglamentos reales; revisar y ampliar los textos antes de la evaluación final.
"""
from pathlib import Path
import csv,json,textwrap
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data';OUT=ROOT/'corpus';IMG=OUT/'imagenes'
OUT.mkdir(exist_ok=True);IMG.mkdir(exist_ok=True)

def read_csv(name):
    with (SRC/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

facts={
 'DOC001':('evaluacion academica','La evaluación de las asignaturas combina evidencias de aprendizaje, actividades formativas y actividades calificadas. Cada docente debe informar los criterios de evaluación y los porcentajes al iniciar el curso. La escala institucional ficticia para el prototipo es de cero a cinco. Una asignatura se aprueba con una nota definitiva igual o superior a tres coma cero. El estudiante puede solicitar revisión de una calificación a través del correo académico del docente y, si persiste una discrepancia, presentar el caso ante la coordinación del programa.'),
 'DOC002':('permanencia academica','La permanencia del estudiante requiere matrícula vigente y cumplimiento de los compromisos académicos. Cuando surgen dificultades de rendimiento, el estudiante puede solicitar orientación de la coordinación del programa y de bienestar estudiantil. La universidad ofrece acompañamiento académico preventivo antes de decisiones relacionadas con continuidad o reingreso. Estas reglas pertenecen exclusivamente a la universidad ficticia del prototipo.'),
}
for r in read_csv('consultas_prueba.csv'):
    key=r['documento_fuente_previsto'].lower()
    if 'matrícula inicial' in key: facts['MAT_INI']=('matricula inicial','Los aspirantes admitidos deben completar el formulario de matrícula, presentar documento de identidad, certificado de estudios previos y constancia de admisión. La oficina de registro académico valida los archivos y comunica el resultado en el portal institucional. Los plazos aplicables son los publicados en el calendario académico de cada período; este documento no establece fechas fijas.')
    if 'cancelación' in key: facts['CANCEL']=('cancelacion asignaturas','La cancelación de una asignatura se solicita mediante el portal académico. El estudiante selecciona la materia, presenta un motivo y confirma el envío. La coordinación revisa las condiciones del calendario y responde por el mismo portal. No se garantiza aprobación automática de la solicitud.')
    if 'homologación' in key: facts['HOMOL']=('homologacion','El estudiante solicita homologación mediante un formulario dirigido al programa académico. Adjunta historial de calificaciones, programa analítico de la asignatura cursada y documento de identidad. Un comité académico revisa contenidos, intensidad y créditos y registra su decisión.')
    if 'bienestar' in key: facts['BIEN']=('bienestar','Bienestar universitario ofrece orientación académica, acompañamiento psicológico, actividades culturales y recreativas y asesoría sobre acceso a apoyos institucionales. El estudiante solicita atención usando los canales institucionales publicados por la universidad ficticia.')

special_by_title={
 'Procedimiento de matrícula inicial':facts['MAT_INI'][1],
 'Procedimiento de cancelación de asignaturas':facts['CANCEL'][1],
 'Guía para homologación de asignaturas':facts['HOMOL'][1],
 'Reglamento de evaluación académica':facts['DOC001'][1],
 'Reglamento de permanencia estudiantil':facts['DOC002'][1],
 'Procedimiento de revisión de calificaciones':facts['DOC001'][1],
 'Guía de bienestar universitario':facts['BIEN'][1],
 'Plan de estudios de Ingeniería de Sistemas - versión 2026':('El plan de estudios del programa de Ingeniería de Sistemas contiene diez niveles académicos. En el nivel uno se encuentra Introducción a la Programación, identificada como IS101, con tres créditos. La oferta y prerrequisitos de otras asignaturas se consultan en el catálogo académico.'),
}
scenarios={
 'reglamentos':['alcance institucional','responsabilidades','consultas y notificaciones','evaluación de actividades','permanencia','seguimiento académico','trámites y solicitudes','registro de decisiones'],
 'procedimientos':['inicio del trámite','documentos necesarios','validación','seguimiento','corrección de datos','cierre de solicitud','canales de atención','estados del proceso'],
 'planes':['organización por semestres','créditos','asignaturas','prerrequisitos','actualización de versiones','orientación del programa','rutas formativas','revisión curricular'],
 'guias':['preparación','objetivos','pasos recomendados','recursos institucionales','seguimiento','preguntas frecuentes','errores comunes','acceso al servicio'],
 'servicios':['descripción','beneficiarios','solicitud de atención','disponibilidad','orientación','acompañamiento','seguimiento','medios de contacto']}

rows=read_csv('plan_corpus_100_documentos.csv')
texts=[]
for i,r in enumerate(rows):
    categoria=r['categoria'];title=r['titulo_previsto'];id_=r['id']
    if title in special_by_title:
        body=special_by_title[title]
    else:
        scenarios_cat=scenarios.get(categoria,scenarios['guias'])
        angle=scenarios_cat[i%len(scenarios_cat)]
        body=(f'Este material académico de demostración de la Universidad Nova describe {title.lower()}. '
              f'Su propósito es orientar la consulta de conocimiento del catálogo {categoria} sobre {angle}. '
              f'Para la etapa de {angle}, el usuario identifica el programa académico relacionado, verifica la versión del documento y revisa el canal oficial descrito por cada dependencia. '
              'La información se debe contrastar con el calendario académico, el catálogo de asignaturas y los procedimientos vigentes de la universidad ficticia. '
              'Las solicitudes se documentan con un identificador, un estado y una respuesta para facilitar el seguimiento. '
              f'El documento {id_} sirve como unidad independiente de recuperación semántica y de búsqueda textual. '
              'No debe interpretarse como normativa de una universidad real.')
    record={'id':id_,'titulo':title,'tipo':categoria,'descripcion':f'Documento ficticio de Universidad Nova sobre {title.lower()}.',
      'fecha_publicacion':'2026-03-01T00:00:00+00:00','idioma':'es','fuente':'Equipo Universidad Nova - corpus ficticio original',
      'contenido_texto':f'{title}. {body}\n\nPreguntas orientadoras: ¿Cuál es el propósito de {title.lower()}? ¿Qué datos debe consultar el estudiante? ¿Cómo se registra y verifica una solicitud?',
      'metadata':{'autor':'Equipo Universidad Nova','version':'1.0','categoria':categoria,'etiquetas':[categoria,'universidad nova','material ficticio']}}
    texts.append(record)
(OUT/'documentos.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2),encoding='utf-8')

font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
try:font=ImageFont.truetype(font_path,24);small=ImageFont.truetype(font_path,18)
except OSError:font=ImageFont.load_default();small=font
images=[]
for i,r in enumerate(read_csv('plan_corpus_50_imagenes.csv')):
    target=r['documento_asociado_previsto']; doc=next((x for x in texts if x['id']==target),texts[i])
    im=Image.new('RGB',(1000,600),(249,250,252)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,1000,85),fill=(19,56,100));d.text((35,25),'UNIVERSIDAD NOVA  /  CONOCIMIENTO ACADEMICO',font=font,fill='white')
    d.text((50,110),f"{r['id']} - {r['tipo'].replace('_',' ').upper()}",font=font,fill=(19,56,100))
    words=textwrap.wrap(doc['titulo'],width=55)
    for j,line in enumerate(words[:3]):d.text((50,158+35*j),line,font=font,fill=(40,45,50))
    # Distintos esquemas visuales originales con tres o cuatro cajas y conectores.
    stages=['Identificar fuente','Revisar información','Aplicar procedimiento','Registrar evidencia']
    y=300
    for j,stage in enumerate(stages):
        x=38+j*242
        d.rounded_rectangle((x,y,x+208,y+100),radius=14,fill=((222-j*10,237-j*7,248-j*3)),outline=(19,56,100),width=3)
        d.text((x+12,y+20),f'{j+1}. {stage.split()[0]}',font=small,fill=(19,56,100))
        d.text((x+12,y+53),stage.split()[-1],font=small,fill=(19,56,100))
        if j<3:
            d.line((x+208,y+50,x+240,y+50),fill=(19,56,100),width=5)
    d.text((50,530),'Material academico ficticio - ilustracion generada para el prototipo RAG',font=small,fill=(65,70,75))
    filename=f"{r['id']}.png";im.save(IMG/filename,optimize=True)
    images.append({'id':r['id'],'documento_id':target,'nombre':r['descripcion_prevista'],'tipo':r['tipo'],'formato':'png',
     'ruta_archivo':str((IMG/filename).relative_to(ROOT)),
     'descripcion':f"{r['descripcion_prevista']}: representación visual de {doc['titulo']}.",
     'etiquetas':['universidad nova',r['tipo'],doc['tipo']], 'metadata':{'ancho':1000,'alto':600}})
(OUT/'imagenes.json').write_text(json.dumps(images,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Generados {len(texts)} documentos y {len(images)} imágenes PNG originales (BORRADORES ficticios, revisar calidad).')
