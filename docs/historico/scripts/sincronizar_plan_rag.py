"""Sincroniza DOC046 del corpus con el catálogo académico REAL de MongoDB.

Desde la raíz del proyecto:
  python -m scripts.sincronizar_plan_rag            # diagnóstico, no escribe
  python -m scripts.sincronizar_plan_rag --aplicar  # actualiza solo DOC046 y sus chunks

No elimina colecciones, documentos ajenos ni imágenes. Guarda respaldos locales.
"""
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
from bson import json_util
from app.config import db, encode_text
from app.chunking import split_all

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / 'corpus' / 'documentos.json'
SOURCE = 'DOC046'
TITLE = 'Plan de estudios de Ingeniería de Sistemas - versión 2026'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--aplicar', action='store_true')
    args = parser.parse_args()

    database = db()
    database.command('ping')
    programa = database.programas.find_one({'nombre': 'Ingeniería de Sistemas'})
    if not programa:
        raise RuntimeError('No se encontró el programa Ingeniería de Sistemas en Atlas')
    plan = database.planes_estudio.find_one(
        {'programa_id': programa['_id']}, sort=[('fecha_inicio_vigencia', -1)]
    )
    if not plan:
        raise RuntimeError('No existe un plan de estudios para ese programa')
    niveles = plan.get('niveles', [])
    if not niveles:
        raise RuntimeError('El plan no tiene niveles embebidos')

    source_items = json.loads(CORPUS.read_text(encoding='utf-8'))
    matches = [x for x in source_items if x.get('id') == SOURCE]
    if len(matches) != 1 or matches[0].get('titulo') != TITLE:
        raise RuntimeError('DOC046 no coincide con el título esperado en corpus/documentos.json')
    source = matches[0]
    actual = database.documentos.find_one({'fuente_id': SOURCE})
    if actual is None:
        raise RuntimeError('DOC046 aún no existe en documentos de Atlas')

    lines = [
        f"{TITLE}.",
        f"El programa {programa['nombre']} ({programa['codigo']}) utiliza el plan académico "
        f"versión {plan.get('version', 'sin versión')}, organizado en {len(niveles)} semestres.",
        f"El plan comprende {plan['total_creditos']} créditos en total.",
    ]
    for nivel in sorted(niveles, key=lambda x: x['semestre']):
        curso_parts = []
        for asignatura in nivel.get('asignaturas', []):
            nombre, codigo = asignatura.get('nombre'), asignatura.get('codigo')
            if not nombre or not codigo:
                # Compatibilidad con datos antiguos donde aún solo existe asignatura_id.
                obj = database.asignaturas.find_one({'_id': asignatura['asignatura_id']})
                if not obj:
                    raise RuntimeError(f"Referencia de asignatura sin resolver: {asignatura['asignatura_id']}")
                nombre, codigo = obj['nombre'], obj['codigo']
            curso_parts.append(f"{nombre} ({codigo}), {asignatura['creditos']} créditos")
        if curso_parts:
            lines.append(f"Semestre {nivel['semestre']}: " + '; '.join(curso_parts) + '.')
    nuevo_texto = '\n'.join(lines)
    print('Documento fuente:', SOURCE)
    print('Plan:', programa['nombre'], 'versión', plan.get('version'))
    print('Contenido propuesto:\n' + nuevo_texto)
    if not args.aplicar:
        print('\nSolo diagnóstico. Ejecuta con --aplicar para guardar los cambios.')
        return

    backup_dir = ROOT / 'data' / 'backups'
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    (backup_dir / f'doc046_corpus_{stamp}.json').write_text(
        json.dumps(source_items, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    prev_chunks = list(database.chunks.find({'doc_id': actual['_id']}))
    (backup_dir / f'doc046_atlas_{stamp}.json').write_text(
        json_util.dumps({'documento': actual, 'chunks': prev_chunks}, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )

    # Calcular todos los embeddings antes de hacer escrituras.
    chunks_por_estrategia = split_all(nuevo_texto)
    new_chunks = []
    for strategy, texts in chunks_por_estrategia.items():
        vectors = encode_text(texts) if texts else []
        if len(vectors) != len(texts):
            raise RuntimeError('Cantidad de embeddings distinta a la de chunks')
        for n, (chunk, vec) in enumerate(zip(texts, vectors)):
            if len(vec) != 384:
                raise RuntimeError('Embedding de chunk no tiene 384 dimensiones')
            new_chunks.append((strategy, n, chunk, [float(x) for x in vec]))

    # Actualiza fuente local y documento Atlas, conservando su _id para referencias existentes.
    source['contenido_texto'] = nuevo_texto
    # No agregar programa_id como texto al JSON local: en Atlas debe ser ObjectId.
    source.pop('programa_id', None)
    database.documentos.update_one(
        {'_id': actual['_id']},
        {'$set': {'contenido_texto': nuevo_texto, 'programa_id': programa['_id']}}
    )
    fecha = actual['fecha_publicacion']
    idioma = actual.get('idioma', 'es')
    now = datetime.now(timezone.utc)
    keys_to_keep = set()
    for strategy, n, chunk, embedding in new_chunks:
        filtro = {'doc_id': actual['_id'], 'estrategia_chunking': strategy, 'chunk_index': n}
        database.chunks.update_one(filtro, {'$set': {
            'chunk_texto': chunk, 'embedding': embedding, 'modelo': 'all-MiniLM-L6-v2',
            'idioma': idioma, 'fecha': fecha, 'fecha_ingesta': now
        }}, upsert=True)
        keys_to_keep.add((strategy, n))
    # Eliminar SOLO fragmentos antiguos del documento DOC046 que ya no existirían.
    stale_ids = [
        x['_id'] for x in database.chunks.find(
            {'doc_id': actual['_id']}, {'_id': 1, 'estrategia_chunking': 1, 'chunk_index': 1}
        ) if (x['estrategia_chunking'], x['chunk_index']) not in keys_to_keep
    ]
    if stale_ids:
        database.chunks.delete_many({'_id': {'$in': stale_ids}, 'doc_id': actual['_id']})
    CORPUS.write_text(json.dumps(source_items, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('\nSincronización completada: DOC046 actualizado en corpus y Atlas.')
    print('Chunks nuevos/actualizados:', len(new_chunks), 'chunks obsoletos eliminados:', len(stale_ids))
    print('Respaldo:', backup_dir)
    print('No se modificaron otras colecciones ni documentos de imagen.')


if __name__ == '__main__':
    main()
