"""Compara las 10 preguntas bajo 3 estrategias con métricas observables.
Recall@5 y MRR@5 sólo se calculan cuando existe documento objetivo exacto.
"""
import csv,time
from pathlib import Path
from app.retrieval import vector_chunks
from app.config import db
ROOT=Path(__file__).resolve().parents[1]

def run():
    with (ROOT/'data/consultas_prueba.csv').open(encoding='utf-8-sig',newline='') as f:
        qs=list(csv.DictReader(f))
    rows=[]
    for q in qs:
        goal=db().documentos.find_one({'titulo':q['documento_fuente_previsto']},{'_id':1})
        target=goal['_id'] if goal else None
        for strategy in ['fixed-size','sentence-aware','semantic']:
            start=time.perf_counter()
            chunks=vector_chunks(q['pregunta'],k=int(q.get('k') or 5),estrategia=strategy,idioma='es')
            elapsed=(time.perf_counter()-start)*1000
            rank=next((i+1 for i,c in enumerate(chunks) if c['doc_id']==target),None) if target else None
            rows.append({'consulta':q['id'],'estrategia':strategy,'chunks_recuperados':len(chunks),
                'mejor_puntaje':round(chunks[0].get('puntaje',0),5) if chunks else '',
                'latencia_ms':round(elapsed,1),'objetivo_encontrado':int(rank is not None) if target else 'SIN_VERDAD_TERRENO',
                'MRR@5':round(1/rank,3) if rank else (0 if target else ''),
                'documentos_ids':';'.join(str(c['doc_id']) for c in chunks)})
    file=ROOT/'data/resultados_experimento.csv'
    with file.open('w',newline='',encoding='utf-8-sig') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
    print(f'Guardadas {len(rows)} ejecuciones en {file}.')
    print('Los valores SIN_VERDAD_TERRENO requieren completar la vinculación al documento fuente.')
if __name__=='__main__':run()
