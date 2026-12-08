"""Integración de catálogo académico y RAG. Copiar a app/academico.py.
No requiere cambios en los validadores ni elimina datos.
"""
from datetime import datetime
import os
import requests
from bson import ObjectId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from .config import db
from .retrieval import vector_chunks

router = APIRouter(tags=['Catálogo académico y RAG'])


def serializable(value):
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k:serializable(v) for k,v in value.items()}
    if isinstance(value, list):
        return [serializable(v) for v in value]
    return value


def parse_oid(value):
    if not ObjectId.is_valid(value):
        raise HTTPException(400, 'Identificador ObjectId inválido')
    return ObjectId(value)


@router.get('/programas')
def listar_programas():
    """Usar para obtener IDs reales para las otras consultas."""
    programs = list(db().programas.find({}, {'codigo':1,'nombre':1,'nivel':1}).sort('nombre',1))
    return {'total':len(programs),'programas':serializable(programs)}


@router.get('/programas/{programa_id}/plan-estudio')
def plan_estudio(programa_id:str):
    program = db().programas.find_one({'_id':parse_oid(programa_id)})
    if program is None:
        raise HTTPException(404,'Programa no encontrado')
    plan = db().planes_estudio.find_one({'programa_id':program['_id']},sort=[('fecha_inicio_vigencia',-1)])
    if plan is None:
        raise HTTPException(404,'Programa sin plan de estudios')
    # Las referencias extendidas ya contienen codigo/nombre y permiten respuesta en una lectura del plan.
    return serializable({'programa':program,'plan':plan})


class PreguntaAcademica(BaseModel):
    pregunta:str=Field(min_length=3)
    programa_id:str
    estrategia_chunking:str='sentence-aware'
    idioma:str='es'
    k:int=Field(default=5, ge=1, le=10)


@router.post('/rag/academico')
def rag_academico(body:PreguntaAcademica):
    program = db().programas.find_one({'_id':parse_oid(body.programa_id)})
    if program is None:
        raise HTTPException(404,'Programa no encontrado')
    plan = db().planes_estudio.find_one({'programa_id':program['_id']},sort=[('fecha_inicio_vigencia',-1)])
    if plan is None:
        raise HTTPException(404,'Programa sin plan de estudios')
    try:
        chunks = vector_chunks(body.pregunta, body.k, body.estrategia_chunking, body.idioma)
    except Exception as exc:
        raise HTTPException(503,f'Error en recuperación vectorial: {type(exc).__name__}') from exc
    # El modelo recibe hechos estructurados verificables Y texto documental recuperado.
    catalogo = []
    for nivel in plan.get('niveles',[]):
        asignaturas = ', '.join(
            f"{a.get('codigo','sin código')}: {a.get('nombre','sin nombre')} ({a.get('creditos','?')} créditos)"
            for a in nivel.get('asignaturas',[])
        )
        catalogo.append(f"Semestre {nivel['semestre']}: {asignaturas}")
    contexto_catalogo = (f"Programa: {program['nombre']} ({program['codigo']}). "
        f"Plan de estudios versión {plan.get('version','desconocida')}. "
        f"Créditos totales: {plan.get('total_creditos','desconocidos')}.\n" + '\n'.join(catalogo))
    contexto_documental = '\n'.join(f"[D{i+1}] {c.get('chunk_texto','')}" for i,c in enumerate(chunks))
    url = os.getenv('OLLAMA_URL','').strip()
    if not url:
        raise HTTPException(503,'OLLAMA_URL no configurado: este endpoint exige generación con LLM')
    model = os.getenv('OLLAMA_MODEL','llama3.2:3b')
    payload = {
        'model':model,'stream':False,
        'system': (
            'Eres el asistente académico de la universidad ficticia Universidad Nova. '
            'Responde en español con datos verificables de los contextos estructurado y documental. '
            'El CATÁLOGO ACADÉMICO es la fuente autoritativa para nombres, códigos, semestres y créditos. '
            'Los DOCUMENTOS RECUPERADOS son fuentes complementarias, pueden contener contenido general. '
            'Si existe alguna discrepancia sobre asignaturas o créditos, prioriza el catálogo. '
            'No inventes requisitos, fechas, códigos o asignaturas. '
            'Cita [CATÁLOGO] al usar datos estructurados y [D1], [D2], etc. al usar documentos. '
            'No cites un documento que no respalde la afirmación. Sé conciso.'
        ),
        'prompt': f"CATÁLOGO ACADÉMICO:\n{contexto_catalogo}\n\nDOCUMENTOS RECUPERADOS:\n{contexto_documental}\n\nPREGUNTA:\n{body.pregunta}",
        'options':{'temperature':0.1},
    }
    try:
        result=requests.post(url.rstrip('/')+'/api/generate',json=payload,timeout=150)
        result.raise_for_status()
        respuesta=result.json()['response']
    except Exception as exc:
        raise HTTPException(503,f'No se pudo generar respuesta con Ollama: {type(exc).__name__}') from exc
    return serializable({
        'pregunta':body.pregunta,'respuesta':respuesta,'modelo':model,
        'catalogo':{'programa_id':program['_id'],'nombre':program['nombre'],
                    'plan_id':plan['_id'],'version':plan.get('version'),
                    'semestres':len(plan.get('niveles',[]))},
        'fuentes_documentales':[{'chunk_id':c['_id'],'doc_id':c.get('doc_id'),
                                 'puntaje':c.get('puntaje'),'fragmento':c.get('chunk_texto','')} for c in chunks]
    })
