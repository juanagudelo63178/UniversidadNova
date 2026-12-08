// Ejecutar con: mongosh "$MONGODB_URI" --file scripts/corregir_esquemas.js
// No contiene claves ni direccion del cluster. No borra documentos ni colecciones.
const dbNova = db.getSiblingDB('UniversidadNovaRAG');
function actualizarValidador(nombre, editar) {
  const info = dbNova.getCollectionInfos({name:nombre})[0];
  if (!info) throw new Error(`Coleccion inexistente: ${nombre}`);
  const schema = info.options.validator.$jsonSchema;
  editar(schema);
  const r = dbNova.runCommand({collMod:nombre,validator:{$jsonSchema:schema},validationLevel:'strict',validationAction:'error'});
  if (!r.ok) throw new Error(`${nombre}: ${tojson(r)}`);
  print(`Validador actualizado: ${nombre}`);
}
// MongoDB Vector Search acepta representaciones numericas compatibles; prohibimos Decimal128.
// Exigir double produce uniformidad para embeddings generados con Python.
for (const [nombre,dimension] of [['chunks',384],['imagenes',512]]) {
  actualizarValidador(nombre, s => {
    s.properties.embedding={bsonType:'array',minItems:dimension,maxItems:dimension,items:{bsonType:'double'}};
  });
}
actualizarValidador('documentos', s => {
  s.properties.idioma={bsonType:'string',enum:['es','en']};
});
// Referencia extendida: solo datos de presentacion de la asignatura, conservando _id y creditos.
actualizarValidador('planes_estudio', s => {
  const a=s.properties.niveles.items.properties.asignaturas.items.properties;
  a.codigo={bsonType:'string'};
  a.nombre={bsonType:'string'};
});
// Los resultados incluyen puntaje y estrategia, manteniendo chunks_recuperados para compatibilidad.
actualizarValidador('consultas', s => {
  s.properties.resultados_recuperados={
    bsonType:'array',items:{bsonType:'object',required:['chunk_id','puntaje','estrategia_chunking'],
      properties:{chunk_id:{bsonType:'objectId'},puntaje:{bsonType:'double',minimum:0,maximum:1},
        estrategia_chunking:{enum:['fixed-size','sentence-aware','semantic']},posicion:{bsonType:['int','long'],minimum:1}}}
  };
});
// Materializa codigo/nombre en planes ya existentes si hay asignaturas cargadas.
const asig=dbNova.asignaturas;
for (const plan of dbNova.planes_estudio.find({})) {
  let cambios=false;
  const niveles=plan.niveles.map(n=>({ ...n, asignaturas:n.asignaturas.map(a=>{
    if (a.codigo && a.nombre) return a;
    const orig=asig.findOne({_id:a.asignatura_id},{projection:{codigo:1,nombre:1}});
    if (!orig) return a;
    cambios=true; return {...a,codigo:orig.codigo,nombre:orig.nombre};
  })}));
  if(cambios) dbNova.planes_estudio.updateOne({_id:plan._id},{$set:{niveles}});
}
print('Correcciones de esquema aplicadas. Revisar mantenimiento de referencias extendidas al cambiar asignaturas.');
