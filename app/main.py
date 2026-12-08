from datetime import datetime,timezone
from io import BytesIO
import os
import requests
from bson import ObjectId
from fastapi import FastAPI,HTTPException,UploadFile,File
from pydantic import BaseModel,Field
from PIL import Image
from .config import db
from .retrieval import vector_chunks,text_docs,images_by_text,images_by_image

app=FastAPI(title='Universidad Nova RAG',version='0.1.0')

class SearchInput(BaseModel):
    pregunta:str=Field(min_length=3)
    modo:str='vectorial'  # vectorial | texto | imagen_texto
    estrategia_chunking:str|None=None
    idioma:str|None='es'
    k:int=Field(default=5,ge=1,le=20)

class RagInput(SearchInput):
    usuario_id:str|None=None

def jsonify(value):
    if isinstance(value,ObjectId): return str(value)
    if isinstance(value,datetime):return value.isoformat()
    if isinstance(value,list):return [jsonify(x) for x in value]
    if isinstance(value,dict):return {k:jsonify(v) for k,v in value.items()}
    return value

@app.get('/health')
def health():
    try:
        db().command('ping')
    except Exception as exc:
        raise HTTPException(503,f'No hay conexiÃ³n a MongoDB: {type(exc).__name__}') from exc
    return {'estado':'ok','base':'UniversidadNovaRAG'}

@app.post('/search')
def search(body:SearchInput):
    try:
        if body.modo=='vectorial':
            records=vector_chunks(body.pregunta,body.k,body.estrategia_chunking,body.idioma)
        elif body.modo=='texto':records=text_docs(body.pregunta,body.k)
        elif body.modo=='imagen_texto':records=images_by_text(body.pregunta,body.k)
        else:raise HTTPException(400,'modo no soportado')
        return {'modo':body.modo,'total':len(records),'resultados':jsonify(records)}
    except HTTPException:raise
    except Exception as exc:raise HTTPException(503,f'BÃºsqueda no disponible: {type(exc).__name__}: {str(exc)[:200]}') from exc

@app.post('/images/search')
async def search_uploaded_image(archivo:UploadFile=File(...),k:int=5):
    if not 1<=k<=20:raise HTTPException(400,'k fuera de rango')
    raw=await archivo.read()
    if len(raw)>5_000_000:raise HTTPException(413,'Archivo demasiado grande')
    try:
        im=Image.open(BytesIO(raw));im.verify()
        im=Image.open(BytesIO(raw)).convert('RGB')
        return {'resultados':jsonify(images_by_image(im,k))}
    except Exception as exc:raise HTTPException(400,f'No se pudo procesar la imagen: {type(exc).__name__}') from exc

@app.post('/rag')
def rag(body:RagInput):
    if body.modo!='vectorial':raise HTTPException(400,'Para /rag use modo vectorial')
    try:chunks=vector_chunks(body.pregunta,body.k,body.estrategia_chunking,body.idioma)
    except Exception as exc:raise HTTPException(503,f'Error de recuperaciÃ³n: {type(exc).__name__}') from exc
    contexto='\n'.join(f'[{i+1}] {c.get("chunk_texto", "")}' for i,c in enumerate(chunks))
    respuesta='No hay documentos recuperados para responder.' if not chunks else ' '.join(c['chunk_texto'][:300] for c in chunks[:2])
    modelo='extractivo_sin_llm'
    # Ollama es opcional y corre en el equipo del usuario; nunca inventamos una respuesta de LLM.
    url=os.getenv('OLLAMA_URL','').strip()
    if chunks and url:

        prompt_sistema = """
                        Eres el asistente acadÃ©mico de Universidad Nova,
                        una universidad ficticia utilizada en un proyecto RAG.

                        REGLAS:
                        1. Los documentos recuperados pertenecen a Universidad Nova.
                        2. Las expresiones "universidad ficticia" y
                        "universidad del prototipo" se refieren a Universidad Nova
                        dentro de esta base de conocimiento.
                        3. Responde en espaÃ±ol, de forma clara y organizada.
                        4. Utiliza exclusivamente la informaciÃ³n del contexto.
                        5. No inventes requisitos, fechas, costos ni reglamentos.
                        6. Prioriza los fragmentos que respondan directamente
                        a la pregunta, aunque no tengan el mayor puntaje.
                        7. Incluye referencias [1], [2], etc., segÃºn corresponda.
                        8. Si la informaciÃ³n es insuficiente, explica quÃ© falta.
                        9. No afirmes que careces de informaciÃ³n si los fragmentos
                        recuperados contienen una respuesta verificable.
                        """

        payload = {
            "model": os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
            "stream": False,
            "system": prompt_sistema,
            "prompt": (
                f"CONTEXTO DOCUMENTAL:\n{contexto}\n\n"
                f"PREGUNTA DEL USUARIO:\n{body.pregunta}\n\n"
                "Redacta una respuesta fundamentada en los documentos."
            ),
            "options": {
                "temperature": 0.1
            }
        }

        try:
            r=requests.post(url.rstrip('/')+'/api/generate',json=payload,timeout=120);r.raise_for_status()
            respuesta=r.json()['response'];modelo=payload['model']
        except Exception as exc:raise HTTPException(503,f'LLM local no disponible: {type(exc).__name__}') from exc
    if body.usuario_id:
        try: user_oid=ObjectId(body.usuario_id)
        except Exception as exc:raise HTTPException(400,'usuario_id invÃ¡lido') from exc
        if not db().usuarios.find_one({'_id':user_oid}):raise HTTPException(404,'usuario_id no existe')
        db().consultas.insert_one({'usuario_id':user_oid,'fecha':datetime.now(timezone.utc),'pregunta':body.pregunta,
            'estrategia_busqueda':'vectorial','chunks_recuperados':[x['_id'] for x in chunks],
            'resultados_recuperados':[{'chunk_id':x['_id'],'puntaje':float(x.get('puntaje',0)),
                    'estrategia_chunking':x.get('estrategia_chunking','fixed-size'),'posicion':i+1} for i,x in enumerate(chunks)],
            'respuesta_generada':respuesta,'modelo_llm':modelo})
    return {'pregunta':body.pregunta,'respuesta':respuesta,'modelo':modelo,
            'generada_por_llm':modelo!='extractivo_sin_llm','fuentes':jsonify(chunks)}

@app.get('/usuarios/{usuario_id}/consultas')
def history(usuario_id:str):
    try: oid=ObjectId(usuario_id)
    except Exception as exc:raise HTTPException(400,'ObjectId invÃ¡lido') from exc
    return {'consultas':jsonify(list(db().consultas.find({'usuario_id':oid}).sort('fecha',-1).limit(50)))}

from .academico import router as academic_router

app.include_router(academic_router)

from .busqueda_texto_imagen import router as busqueda_texto_imagen_router
app.include_router(busqueda_texto_imagen_router)
