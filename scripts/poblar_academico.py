"""Crea datos ficticios de apoyo al RAG, sin borrar ni modificar documentos existentes.
Requiere MONGODB_URI en .env, PyMongo y python-dotenv.
Uso: python scripts/poblar_academico.py
"""
from __future__ import annotations
import hashlib
import os
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
URI = os.getenv('MONGODB_URI')
if not URI:
    raise SystemExit('Falta MONGODB_URI en .env local; no uses credenciales en el script.')
client = MongoClient(URI, serverSelectionTimeoutMS=12000)
client.admin.command('ping')
db = client['UniversidadNovaRAG']
rng = random.Random(20261207)

def oid(kind: str, code: str) -> ObjectId:
    return ObjectId(hashlib.sha256(f'UNOVA-SEED-2026::{kind}::{code}'.encode()).hexdigest()[:24])

def insert_once(coll: str, code: str, doc: dict):
    _id = oid(coll, code)
    db[coll].update_one({'_id': _id}, {'$setOnInsert': {'_id': _id, **doc}}, upsert=True)
    return _id

def date(year, month, day):
    return datetime(year, month, day, tzinfo=timezone.utc)

# 1. Catálogo de facultades y programas.
fac_names = ['Facultad de Ingeniería', 'Facultad de Ciencias', 'Facultad de Humanidades',
             'Facultad de Ciencias Económicas', 'Facultad de Salud']
fac_ids = [insert_once('facultades', f'F{i:02}', {'codigo': f'NOVA-F{i:02}', 'nombre': name,
           'descripcion': f'Unidad académica ficticia de Universidad Nova: {name}.', 'estado':'activo'})
           for i,name in enumerate(fac_names,1)]
programas = ['Ingeniería de Sistemas', 'Ingeniería Industrial', 'Ingeniería Ambiental',
            'Matemáticas', 'Biología', 'Física', 'Historia', 'Comunicación Social',
            'Filosofía', 'Administración de Empresas', 'Economía', 'Enfermería']
prog_ids = []
for i,name in enumerate(programas,1):
    fac = [0,0,0,1,1,1,2,2,2,3,3,4][i-1]
    prog_ids.append(insert_once('programas', f'P{i:02}',
        {'codigo':f'NOVA-P{i:02}', 'nombre':name,'nivel':'pregrado',
         'duracion_semestres':10,'facultad_id':fac_ids[fac],'estado':'activo'}))

# 2. Asignaturas compartidas y planes con referencias extendidas (una lectura para nombre y código).
subjects = [
    'Introducción a la Programación','Matemáticas I','Lectura y Escritura Académica',
    'Fundamentos de Investigación','Estadística Básica','Ética Profesional',
    'Bases de Datos','Redes de Datos','Sistemas Operativos','Algoritmos',
    'Seguridad Informática','Diseño de Software','Cálculo II','Álgebra Lineal',
    'Metodología de Investigación','Gestión de Proyectos','Modelado de Sistemas',
    'Comunicación Científica','Análisis de Datos','Trabajo de Grado'
]
subject_records=[]
for i in range(80):
    number=i+1
    title=subjects[i%len(subjects)] + (f' - módulo {i//len(subjects)+1}' if i >= len(subjects) else '')
    code=f'NOVA-A{number:03}'
    prev=[subject_records[i-1]['id']] if i>0 and i%10 not in [0,1] else []
    sid=insert_once('asignaturas', code,
        {'codigo':code,'nombre':title,'creditos':4,
         'descripcion':f'Asignatura ficticia de Universidad Nova: {title}.',
         'prerrequisitos':prev,'estado':'activo'})
    subject_records.append({'id':sid,'codigo':code,'nombre':title})
for i,pid in enumerate(prog_ids):
    # 10 semestres x 4 asignaturas; referencias extendidas y estables.
    start=(i*5)%80
    chosen=[subject_records[(start+j)%80] for j in range(40)]
    levels=[{'semestre': sem+1,
             'asignaturas':[{'asignatura_id':a['id'],'codigo':a['codigo'],
                             'nombre':a['nombre'],'creditos':4}
                            for a in chosen[sem*4:(sem+1)*4]]}
            for sem in range(10)]
    insert_once('planes_estudio', f'PLAN-P{i+1:02}',
       {'programa_id':pid,'version':'2026-1','fecha_inicio_vigencia':date(2026,1,15),
        'total_creditos':160,'niveles':levels})

# 3. Estudiantes, docentes y aulas (sin identidades reales).
student_ids=[]
for i in range(100):
    student_ids.append(insert_once('estudiantes',f'E{i+1:03}',
         {'codigo_estudiante':f'NOVA-E{i+1:03}','nombre':f'Estudiante Ficticio {i+1:03}',
          'correo':f'estudiante{i+1:03}@ejemplo.invalid',
          'programa_id':prog_ids[i%12], 'estado':'activo',
          'contacto':{'telefono':'0000000000','ciudad':'Ciudad Nova'}}))
teacher_ids=[]
for i in range(25):
    teacher_ids.append(insert_once('docentes', f'D{i+1:03}',
         {'codigo':f'NOVA-D{i+1:03}','nombre':f'Docente Ficticio {i+1:03}',
          'correo':f'docente{i+1:03}@ejemplo.invalid',
          'area':['Ingeniería','Ciencias','Humanidades','Gestión','Salud'][i%5],
          'estado':'activo'}))
room_ids=[]
for i in range(20):
    room_ids.append(insert_once('aulas',f'S{i+1:03}',
        {'codigo':f'NOVA-S{i+1:03}','edificio':f'Bloque {(i//5)+1}', 'capacidad':35,
         'tipo':'laboratorio' if i%4==0 else 'salon',
         'recursos':['proyector','internet','tablero'], 'estado':'disponible'}))

# 4. Cuatro períodos y 60 grupos (15 por período); cada programa está representado por período.
period_specs=[('2025-1',date(2025,2,1),date(2025,6,10)),
              ('2025-2',date(2025,8,1),date(2025,12,5)),
              ('2026-1',date(2026,2,1),date(2026,6,12)),
              ('2026-2',date(2026,8,1),date(2026,12,12))]
period_ids=[]
for code,start,end in period_specs:
    period_ids.append(insert_once('periodos_academicos',code,
        {'codigo':code,'nombre':f'Período académico {code}',
         'fecha_inicio':start,'fecha_fin':end,
         'estado':'activo' if code=='2026-2' else 'finalizado'}))
groups_for={}
evals_for_group={}
for p,(code,_,_) in enumerate(period_specs):
    for j in range(15):
        prog_index=j%12
        subj=subject_records[(prog_index*5+j%4)%80]
        group_code=f'NOVA-G-{code}-{j+1:02}'
        gid=insert_once('grupos',group_code,
           {'codigo':group_code,'asignatura_id':subj['id'],'periodo_id':period_ids[p],
            'docentes':[teacher_ids[(p*15+j)%25]],'capacidad':35,
            'modalidad':'presencial','estado':'abierto' if p==3 else 'cerrado',
            'horarios':[{'dia':['lunes','martes','miercoles','jueves','viernes'][j%5],
                         'hora_inicio':'08:00','hora_fin':'10:00',
                         'aula_id':room_ids[(p*15+j)%20]}]})
        groups_for.setdefault((p,prog_index),[]).append(gid)
        evals_for_group[gid]=[
          insert_once('evaluaciones',f'{group_code}-EV{n}',
            {'grupo_id':gid,'nombre':'Evaluación parcial' if n==1 else 'Proyecto aplicado',
             'tipo':'parcial' if n==1 else 'proyecto',
             'porcentaje':40 if n==1 else 60,
             'fecha':period_specs[p][1]+timedelta(days=45 if n==1 else 90)})
          for n in (1,2)]

# 5. 150 matrículas y 300 calificaciones sobre grupos del mismo programa y período.
for i in range(150):
    student_index=i%100
    p=2 if i<100 else 3
    prog_index=student_index%12
    available=groups_for[(p,prog_index)]
    gid=available[(i//12)%len(available)]
    stid=student_ids[student_index]
    code=f'M-{student_index+1:03}-{period_specs[p][0]}'
    insert_once('matriculas',code,
         {'estudiante_id':stid,'periodo_id':period_ids[p],
          'fecha':period_specs[p][1]-timedelta(days=8),
          'estado':'finalizada' if p==2 else 'activa',
          'grupos':[{'grupo_id':gid,'estado':'finalizado' if p==2 else 'inscrito'}]})
    for n,eid in enumerate(evals_for_group[gid],1):
        insert_once('calificaciones',f'{code}-EV{n}',
             {'estudiante_id':stid,'evaluacion_id':eid,'grupo_id':gid,
              'valor':round(rng.uniform(3.0,4.9),2),
              'observacion':'Calificación ficticia para demostración.'})

# 6. Cuentas de demostración RAG; no son credenciales de inicio de sesión.
for i in range(30):
    insert_once('usuarios',f'U{i+1:03}',
       {'nombre':f'Usuario Demo {i+1:03}',
        'correo':f'usuario{i+1:03}@ejemplo.invalid',
        'rol':['estudiante','docente','administrador'][i%3],'estado':'activo'})

print('Carga académica terminada. No se eliminó ni reemplazó ningún documento.')
for name in ('facultades','programas','planes_estudio','asignaturas','estudiantes',
             'docentes','periodos_academicos','grupos','aulas','matriculas',
             'evaluaciones','calificaciones','usuarios','consultas'):
    print(f'{name}: {db[name].count_documents({})}')
print('IMPORTANTE: consultas se llena al utilizar POST /rag con usuario_id válido.')
