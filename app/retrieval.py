"""Búsquedas reales en los índices ya creados en Atlas."""
from .config import db, encode_text, encode_clip_text, encode_clip_image

def vector_chunks(pregunta, k=5, estrategia=None, idioma=None):
    if not 1<=k<=20: raise ValueError('k debe estar entre 1 y 20')
    filt={}
    if estrategia:filt['estrategia_chunking']=estrategia
    if idioma:filt['idioma']=idioma
    stage={'index':'vector_index','path':'embedding', 'queryVector':encode_text([pregunta])[0], 'numCandidates':max(100,k*20), 'limit':k}
    if filt:stage['filter']=filt
    pipe=[{'$vectorSearch':stage},{'$project':{'doc_id':1,'chunk_texto':1,'estrategia_chunking':1,'idioma':1,'puntaje':{'$meta':'vectorSearchScore'}}}]
    return list(db().chunks.aggregate(pipe))

def text_docs(pregunta,k=5):
    return list(db().documentos.find({'$text':{'$search':pregunta}}, {'titulo':1,'contenido_texto':1,'metadata':1,'puntaje':{'$meta':'textScore'}}).sort([('puntaje',{'$meta':'textScore'})]).limit(k))

def image_search(vector,k=5):
    pipe=[{'$vectorSearch':{'index':'vector_index_img','path':'embedding','queryVector':vector,'numCandidates':max(100,k*20),'limit':k}},
        {'$project':{'doc_id':1,'descripcion':1,'ruta_archivo':1,'puntaje':{'$meta':'vectorSearchScore'}}}]
    return list(db().imagenes.aggregate(pipe))

def images_by_text(text,k=5):return image_search(encode_clip_text(text),k)

def images_by_image(image,k=5):return image_search(encode_clip_image(image),k)
