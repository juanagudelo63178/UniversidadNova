"""Sincroniza las 50 imágenes y sus embeddings CLIP en la colección existente imagenes.
Desde la raíz del repositorio:
  python scripts/actualizar_imagenes_atlas.py             # Previsualización / preflight
  python scripts/actualizar_imagenes_atlas.py --aplicar    # Actualiza Atlas
No modifica documentos, chunks, consultas ni otros registros.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse,json,math
from PIL import Image
from bson.json_util import dumps
from app.config import db, encode_clip_image

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'corpus'/'imagenes.json'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--aplicar',action='store_true',help='Actualiza la colección imagenes (50 registros)')
    args=parser.parse_args()
    entries=json.loads(MANIFEST.read_text(encoding='utf-8'))
    keys=[e['id'] for e in entries]
    if len(entries)!=50 or len(set(keys))!=50 or set(keys)!={f'IMG{i:03d}' for i in range(1,51)}:
        raise RuntimeError('El manifiesto debe contener exactamente IMG001-IMG050 sin duplicados')
    all_paths=[]
    for e in entries:
        path=ROOT/Path(e['ruta_archivo'])
        if not path.is_file():raise FileNotFoundError(path)
        with Image.open(path) as im:
            if im.format !='PNG':raise ValueError(f'No es PNG: {path}')
            all_paths.append((e,path,im.size))
    database=db();database.command('ping')
    original=list(database.imagenes.find({'fuente_id':{'$in':keys}}))
    by_src={r['fuente_id']:r for r in original}
    missing=[key for key in keys if key not in by_src]
    if missing: raise RuntimeError('Faltan registros en Atlas: '+', '.join(missing))
    print(f'Preverificación: {len(all_paths)} archivos PNG, {len(original)} registros existentes en Atlas')
    for e,path,size in all_paths:
        parent=database.documentos.find_one({'fuente_id':e['documento_id']},{'_id':1})
        if not parent or parent['_id']!=by_src[e['id']]['doc_id']:
            raise RuntimeError(f'Referencia padre inconsistente para {e["id"]} -> {e["documento_id"]}')
    if not args.aplicar:
        print('Modo diagnóstico: sin escrituras. Para actualizar, usa --aplicar.')
        return
    backup_dir=ROOT/'data';backup_dir.mkdir(exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    backup=backup_dir/f'backup_imagenes_antes_{stamp}.json'
    backup.write_text(dumps(original,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Respaldo local de los registros anteriores:',backup)
    updated=0
    for e,path,size in all_paths:
        with Image.open(path) as pil:
            vector=[float(v) for v in encode_clip_image(pil.convert('RGB'))]
        if len(vector)!=512 or not all(math.isfinite(v) for v in vector):
            raise RuntimeError('Embedding CLIP inválido: '+e['id'])
        meta={**e['metadata'],'ancho':size[0],'alto':size[1]}
        result=database.imagenes.update_one(
            {'_id':by_src[e['id']]['_id'],'fuente_id':e['id']},
            {'$set':{
                'nombre':e['nombre'],'tipo':e['tipo'],'formato':'png',
                'ruta_archivo':e['ruta_archivo'],'descripcion':e['descripcion'],
                'etiquetas':e['etiquetas'],'metadata':meta,
                'embedding':vector,'modelo':'clip-vit-base-patch32'
            }}
        )
        if result.matched_count!=1: raise RuntimeError('No se actualizó: '+e['id'])
        updated+=1
        print(f'{e["id"]}: vector 512 actualizado ({updated}/50)')
    print(f'Finalizado: {updated} documentos de imagen actualizados. Colecciones documentos/chunks intactas.')

if __name__=='__main__':main()
