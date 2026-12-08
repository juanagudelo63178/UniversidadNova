"""Audita embeddings CLIP de las imágenes locales y permite actualizar SOLO imagenes en Atlas.
Colocar en scripts/reindexar_imagenes.py y ejecutar desde la raíz del proyecto:
python scripts/reindexar_imagenes.py
python scripts/reindexar_imagenes.py --aplicar
"""
import argparse
import json
import math
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import db, encode_clip_image
MANIFEST = ROOT / "corpus" / "imagenes.json"

def cosine(a, b):
    producto = sum(x*y for x,y in zip(a,b))
    na=math.sqrt(sum(x*x for x in a))
    nb=math.sqrt(sum(y*y for y in b))
    return producto/(na*nb) if na and nb else 0.0

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--aplicar",action="store_true",help="Actualiza embeddings SOLO de imagenes ya existentes en Atlas")
    args=parser.parse_args()
    entries=json.loads(MANIFEST.read_text(encoding="utf-8"))
    vectores={}
    tamaños={}
    for entry in entries:
        imgpath=ROOT/entry["ruta_archivo"]
        if not imgpath.exists():
            raise FileNotFoundError(f"Imagen no encontrada: {imgpath}")
        with Image.open(imgpath) as img:
            img=img.convert("RGB")
            tamaños[entry["id"]]=img.size
            v=[float(x) for x in encode_clip_image(img)]
        if len(v)!=512 or not all(math.isfinite(x) for x in v):
            raise ValueError(f"Embedding CLIP inválido para {entry['id']}")
        vectores[entry["id"]]=v
    pairs=sorted(
        [(cosine(vectores[a],vectores[b]),a,b)
         for i,a in enumerate(vectores) for b in list(vectores)[i+1:]],
        reverse=True
    )
    average=sum(v for v,_,_ in pairs)/len(pairs) if pairs else 0
    close=sum(v>0.99 for v,_,_ in pairs)
    print(f"Imágenes examinadas: {len(vectores)}")
    print(f"Similitud coseno media entre pares: {average:.6f}")
    print(f"Pares con coseno > 0.99: {close}/{len(pairs)}")
    print("5 pares más similares:",[(a,b,round(sim,6)) for sim,a,b in pairs[:5]])
    if not args.aplicar:
        print("MODO DIAGNÓSTICO: no se escribió en Atlas. Para actualizar usa --aplicar.")
        return
    database=db()
    database.command("ping")
    faltantes=[]
    actualizados=0
    for entry in entries:
        filtro={"fuente_id":entry["id"]}
        result=database.imagenes.update_one(
            filtro,
            {"$set":{"embedding":vectores[entry["id"]],
                     "modelo":"clip-vit-base-patch32",
                     "metadata.ancho":tamaños[entry["id"]][0],
                     "metadata.alto":tamaños[entry["id"]][1]}}
        )
        if result.matched_count:
            actualizados+=1
        else:
            faltantes.append(entry["id"])
    print(f"Atlas actualizado: {actualizados} imágenes")
    if faltantes:
        print("No se encontraron en Atlas estos fuente_id:", ", ".join(faltantes))
    print("Las colecciones documentos y chunks NO fueron modificadas.")

if __name__ == "__main__":
    main()
