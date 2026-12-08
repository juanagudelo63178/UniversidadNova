// mongosh "$MONGODB_URI" --file scripts/verificar_entorno.js
const base=db.getSiblingDB('UniversidadNovaRAG');
const names=base.getCollectionNames().sort();
print('MongoDB version:',base.version());
print('Colecciones:',names.length, names.join(', '));
for(const n of ['documentos','chunks','imagenes','consultas','planes_estudio']) {
 const c=base.getCollection(n);
 print(n, 'documentos=',c.estimatedDocumentCount(), 'indices=',c.getIndexes().map(x=>x.name));
 const info=base.getCollectionInfos({name:n})[0];
 print(n,'validador=',Boolean(info?.options?.validator?.$jsonSchema));
}
for(const n of ['chunks','imagenes']) {
 try { print(n, 'indicesBusqueda=',base.getCollection(n).getSearchIndexes().map(x=>({name:x.name,status:x.status,queryable:x.queryable}))); }
 catch(e){ print(n,'indicesBusqueda: consultar interfaz Atlas:',e.message); }
}
