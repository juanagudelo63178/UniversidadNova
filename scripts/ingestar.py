"""Carga reales embeddings a MongoDB Atlas desde corpus/; idempotente por campo fuente_id.
Uso: python -m scripts.ingestar [--solo-documentos] [--limite 5]
"""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
from app.config import db,encode_text,encode_clip_image
from app.chunking import split_all
from bson import ObjectId
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

def run(limite=None,solo_documentos=False):
    database=db();database.command('ping')
    docs=json.loads((ROOT/'corpus/documentos.json').read_text(encoding='utf-8'))
    images=json.loads((ROOT/'corpus/imagenes.json').read_text(encoding='utf-8'))
    if limite:docs=docs[:limite];images=[im for im in images if im['documento_id'] in {x['id'] for x in docs}]
    print(f'Cargando {len(docs)} documentos con tres estrategias...')
    ids={}
    for doc in docs:
        src=doc['id'];payload={k:v for k,v in doc.items() if k not in ['id','fecha_publicacion']}
        payload.update({'fuente_id':src,'fecha_publicacion':datetime.fromisoformat(doc['fecha_publicacion'])})
        res=database.documentos.update_one({'fuente_id':src},{'$set':payload},upsert=True)
        oid=res.upserted_id or database.documentos.find_one({'fuente_id':src},{'_id':1})['_id'];ids[src]=oid
        divided=split_all(doc['contenido_texto'])
        for strategy,pieces in divided.items():
            vectors=encode_text(pieces)
            if any(len(v)!=384 for v in vectors):raise ValueError('Embedding de texto no tiene 384 dimensiones')
            for n,(piece,vector) in enumerate(zip(pieces,vectors)):
                key={'doc_id':oid,'estrategia_chunking':strategy,'chunk_index':n}
                database.chunks.update_one(key,{'$set':{'chunk_texto':piece,'embedding':[float(x) for x in vector],
                  'modelo':'all-MiniLM-L6-v2','idioma':doc['idioma'],'fecha':datetime.fromisoformat(doc['fecha_publicacion']),
                  'fecha_ingesta':datetime.now(timezone.utc)}},upsert=True)
        print(f'  {src} -> {sum(map(len,divided.values()))} chunks')
    if solo_documentos:return
    for im in images:
        oid=ids[im['documento_id']]
        with Image.open(ROOT/im['ruta_archivo']) as pil:
            embedding=encode_clip_image(pil)
        if len(embedding)!=512:raise ValueError('Embedding CLIP no tiene 512 dimensiones')
        item={k:v for k,v in im.items() if k not in ('id','documento_id')}
        item.update({'fuente_id':im['id'],'doc_id':oid,'embedding':[float(x) for x in embedding],
            'modelo':'clip-vit-base-patch32'})
        res=database.imagenes.update_one({'fuente_id':im['id']},{'$set':item},upsert=True)
        img_oid=res.upserted_id or database.imagenes.find_one({'fuente_id':im['id']},{'_id':1})['_id']
        database.documentos.update_one({'_id':oid},{'$addToSet':{'imagenes':img_oid}})
        print(f'  {im["id"]} -> imagen CLIP 512')
    print('Carga completada. Verificar índices vectoriales READY y realizar /search.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--limite',type=int,default=None);parser.add_argument('--solo-documentos',action='store_true')
    args=parser.parse_args();run(args.limite,args.solo_documentos)
