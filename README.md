# Universidad Nova RAG

**Sistema de recuperación aumentada por generación (RAG) multimodal sobre MongoDB Atlas**

Proyecto académico desarrollado para la asignatura **Bases de Datos No Relacionales**. Su objetivo es implementar una base de datos documental y un sistema de consulta inteligente para una universidad ficticia denominada *Universidad Nova*.

El sistema combina información académica estructurada, documentos textuales e imágenes para realizar consultas mediante búsqueda tradicional, recuperación vectorial y generación de respuestas con un modelo de lenguaje local.

> **Aviso:** Universidad Nova es una institución ficticia. Los documentos, asignaturas y registros académicos son datos sintéticos utilizados con fines educativos. El sistema no realiza trámites académicos reales.

## 1. Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| MongoDB Atlas | Base de datos NoSQL y almacenamiento vectorial |
| MongoDB Atlas Vector Search | Recuperación por similitud vectorial |
| Python | Desarrollo e integración |
| FastAPI | API REST y documentación Swagger |
| Sentence Transformers | Embeddings de texto de 384 dimensiones |
| CLIP | Embeddings multimodales de 512 dimensiones |
| Ollama | Ejecución local del modelo de lenguaje |
| Llama 3.2 3B | Generación de respuestas basadas en contexto |

La aplicación se ejecuta localmente y utiliza MongoDB Atlas como servicio de almacenamiento.

## 2. Arquitectura del sistema

El proyecto integra tres componentes principales.

**Base de datos académica:** almacena información sobre facultades, programas, asignaturas, planes de estudio, estudiantes, docentes y procesos académicos.

**Sistema de recuperación:** transforma documentos e imágenes en vectores, almacenados en MongoDB para realizar búsquedas por similitud.

**Sistema RAG:** recupera información relevante y la proporciona a Llama 3.2 para generar respuestas contextualizadas.

El catálogo académico también puede consultarse directamente y utilizarse como fuente estructurada de información para el RAG.

## 3. Modelo de datos

La base de datos se denomina `UniversidadNovaRAG` y contiene 17 colecciones.

| Categoría | Colecciones |
|---|---|
| Organización académica | `facultades`, `programas`, `planes_estudio`, `asignaturas` |
| Comunidad universitaria | `estudiantes`, `docentes`, `usuarios` |
| Gestión académica | `periodos_academicos`, `grupos`, `aulas`, `matriculas`, `evaluaciones`, `calificaciones` |
| Sistema RAG | `documentos`, `chunks`, `imagenes`, `consultas` |

Se utilizan tanto documentos embebidos como referencias entre colecciones.

Por ejemplo, los planes de estudio incorporan información de las asignaturas por semestre, mientras mantienen referencias a sus documentos correspondientes.

Esta estrategia facilita consultar estructuras académicas relacionadas sin realizar múltiples operaciones adicionales para cada asignatura.

## 4. Corpus documental

El proyecto incluye un corpus sintético de:

- **100 documentos textuales** sobre información y procedimientos universitarios.
- **50 imágenes PNG** relacionadas con temas académicos.
- **Tres estrategias de fragmentación:** `fixed-size`, `sentence-aware` y `semantic`.

Los documentos se almacenan en `documentos` y sus fragmentos vectorizados en `chunks`.

Las imágenes y sus embeddings se almacenan en `imagenes`.

Los archivos fuente se encuentran en:

```text
corpus/
├── documentos.json
├── imagenes.json
└── imagenes/
    ├── IMG001.png
    ├── ...
    └── IMG050.png
```

El corpus corresponde a una universidad ficticia y no debe interpretarse como documentación institucional oficial.

## 5. Requisitos previos

Para ejecutar la aplicación se necesita:

- Python y las dependencias especificadas en `requirements.txt`.
- MongoDB Atlas con las 17 colecciones, validadores e índices configurados.
- Acceso a Internet para descargar inicialmente los modelos de embeddings.
- Ollama instalado si se desea utilizar generación local mediante Llama 3.2.
- Recursos suficientes para ejecutar los modelos de texto y CLIP.

**Importante:** los scripts de migración incluidos no constituyen por sí solos un instalador completo para un clúster vacío. La configuración inicial de las colecciones, validadores e índices debe estar preparada antes de ejecutar la ingesta.

## 6. Instalación del proyecto

Clonar el repositorio y ubicarse en su directorio principal.

Crear el entorno virtual:

```powershell
python -m venv .venv
```

Activarlo en PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instalar las dependencias:

```powershell
pip install -r requirements.txt
```

### Configuración de variables de entorno

Crear un archivo `.env` a partir de `.env.example`:

```powershell
Copy-Item .env.example .env
```

Configurar la conexión correspondiente a MongoDB Atlas y, si se utilizará Ollama, las variables de su servidor local.

Las variables principales son:

```dotenv
MONGODB_URI=mongodb+srv://USUARIO:CONTRASENA@CLUSTER.mongodb.net/
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b
```

Los valores mostrados son ejemplos. Deben reemplazarse localmente por los correspondientes al entorno de ejecución.

**Nunca publicar el archivo `.env` ni credenciales reales.**

## 7. Preparación de MongoDB Atlas

El clúster debe contener la base de datos `UniversidadNovaRAG` con sus 17 colecciones.

La configuración implementada incluye:

- Validadores de esquema.
- Índices convencionales y compuestos.
- Índice de texto sobre documentos.
- Índice vectorial `vector_index` en `chunks`, con vectores de 384 dimensiones.
- Índice vectorial `vector_index_img` en `imagenes`, con vectores de 512 dimensiones.

Los índices vectoriales deben encontrarse en estado `READY`.

Para instalaciones existentes que requieran las correcciones de validación utilizadas durante el desarrollo, está disponible:

```text
scripts/corregir_esquemas.js
```

Este archivo contiene modificaciones sobre colecciones existentes y no debe confundirse con un script de creación inicial.

Una vez conectado a la base de datos correcta desde `mongosh`, puede ejecutarse mediante:

```javascript
.load("scripts/corregir_esquemas.js")
```

Se recomienda revisar las modificaciones antes de aplicarlas sobre una base con datos.

Para comprobar la conexión desde Python:

```powershell
python scripts/verificar_conexion.py
```

También se incluye `scripts/verificar_entorno.js` para revisar la configuración en MongoDB.

## 8. Carga de datos

El repositorio incluye el corpus documental definitivo en `corpus/`.

Para realizar la ingesta de documentos e imágenes:

```powershell
python -m scripts.ingestar
```

La ingesta procesa el contenido documental y genera embeddings utilizando los modelos configurados.

Para cargar los datos académicos sintéticos:

```powershell
python -m scripts.poblar_academico
```

**Precaución:** antes de repetir una ingesta o una población de datos sobre una base existente, revisar el comportamiento del script para evitar duplicaciones o sobrescrituras.

Los archivos históricos de generación y mantenimiento se conservan en `docs/historico/` como registro del proceso de desarrollo, pero no forman parte del procedimiento habitual de ejecución.

## 9. Configuración de Ollama

Para utilizar generación de respuestas mediante un modelo de lenguaje local, instalar Ollama y descargar el modelo:

```powershell
ollama pull llama3.2:3b
```

Verificar los modelos disponibles:

```powershell
ollama list
```

Asegurarse de que el servicio de Ollama esté ejecutándose y sea accesible en la dirección configurada.

El modelo utilizado en las pruebas del proyecto fue:

```text
llama3.2:3b
```

## 10. Ejecutar la API

Desde la carpeta principal del proyecto:

```powershell
uvicorn app.main:app --reload
```

Abrir Swagger en:

`http://127.0.0.1:8000/docs`

La API permite ejecutar las consultas directamente desde el navegador.

### Endpoints principales

| Método | Endpoint | Función |
|---|---|---|
| GET | `/health` | Comprobar disponibilidad del servicio |
| POST | `/search` | Recuperación de información mediante distintos modos |
| POST | `/rag` | Preguntas y respuestas con recuperación documental |
| POST | `/images/search` | Búsqueda de imágenes a partir de otra imagen |
| POST | `/images/search/text` | Búsqueda de imágenes a partir de una descripción |
| GET | `/programas` | Consultar programas académicos |
| GET | `/programas/{programa_id}/plan-estudio` | Consultar el plan académico de un programa |
| POST | `/rag/academico` | RAG con catálogo académico y documentos |
| GET | `/usuarios/{usuario_id}/consultas` | Consultar historial de preguntas |

### Ejemplo: búsqueda vectorial

**POST `/search`**

```json
{
  "pregunta": "¿Cómo se solicita la matrícula inicial?",
  "modo": "vectorial",
  "estrategia_chunking": "sentence-aware",
  "idioma": "es",
  "k": 5
}
```

### Ejemplo: RAG académico

**POST `/rag/academico`**

```json
{
  "pregunta": "¿Qué asignaturas aparecen en el primer semestre de Ingeniería de Sistemas y cuántos créditos tienen?",
  "programa_id": "8c0e2b9eb5479662eba0abde",
  "estrategia_chunking": "sentence-aware",
  "idioma": "es",
  "k": 5
}
```

Este endpoint combina el plan de estudios almacenado en MongoDB con los documentos recuperados mediante búsqueda vectorial.

### Ejemplo: búsqueda texto-imagen

**POST `/images/search/text`**

```json
{
  "descripcion": "Diagrama académico sobre evaluación y calificaciones",
  "k": 5
}
```

Devuelve imágenes ordenadas por su puntaje de similitud vectorial.

## 11. Evaluación experimental

El proyecto incluye una comparación entre tres estrategias de chunking:

1. `fixed-size`
2. `sentence-aware`
3. `semantic`

Se ejecutaron diez consultas de prueba para cada estrategia, utilizando recuperación vectorial.

El experimento puede ejecutarse mediante:

```powershell
python -m scripts.probar_consultas
```

Los resultados generados durante el desarrollo están disponibles en:

```text
data/resultados_experimento.csv
```

Las consultas de prueba se encuentran en:

```text
data/consultas_prueba.csv
```

El experimento permite comparar resultados recuperados, puntajes y tiempos de ejecución.

Los resultados deben interpretarse teniendo en cuenta la disponibilidad y calidad de las referencias utilizadas como verdad de terreno.

## 12. Resultados funcionales

Durante el desarrollo se verificaron las siguientes capacidades:

- Conexión y operaciones con MongoDB Atlas.
- Almacenamiento de documentos y embeddings.
- Recuperación textual y vectorial.
- Recuperación imagen-imagen mediante CLIP.
- Recuperación texto-imagen mediante CLIP.
- Generación de respuestas con Llama 3.2.
- Consulta del catálogo académico estructurado.
- Integración del catálogo con recuperación documental.
- Almacenamiento del historial de consultas.
- Comparación experimental de estrategias de chunking.

### Limitaciones conocidas

La búsqueda texto-imagen devuelve resultados vectoriales, pero algunas consultas no recuperan imágenes del tema esperado. Su relevancia requiere mejoras posteriores.

El corpus contiene información sintética creada para demostrar el sistema y puede presentar limitaciones de variedad y calidad editorial.

La API fue desarrollada como prototipo académico local y **no incluye un sistema completo de autenticación y autorización**. No debe exponerse públicamente sin implementar controles de seguridad.

## 13. Seguridad

- No incluir credenciales reales en el repositorio.
- Mantener `.env` excluido mediante `.gitignore`.
- Utilizar cuentas de MongoDB Atlas con permisos adecuados.
- Revocar las credenciales que hayan sido expuestas durante el desarrollo.
- No publicar datos privados ni archivos de respaldo sensibles.
- No utilizar esta implementación como sistema institucional de producción.

## 14. Organización del proyecto

```text
UniversidadNova/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── retrieval.py
│   ├── chunking.py
│   ├── academico.py
│   └── busqueda_texto_imagen.py
├── corpus/
│   ├── documentos.json
│   ├── imagenes.json
│   └── imagenes/
├── scripts/
│   ├── ingestar.py
│   ├── poblar_academico.py
│   ├── probar_consultas.py
│   ├── actualizar_imagenes_atlas.py
│   ├── corregir_esquemas.js
│   ├── verificar_entorno.js
│   └── verificar_conexion.py
├── data/
│   ├── consultas_prueba.csv
│   ├── resultados_experimento.csv
│   └── archivos de planificación del corpus
├── docs/
│   └── historico/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 15. Alcance del proyecto

Universidad Nova RAG constituye una demostración académica de integración entre modelado documental NoSQL, almacenamiento vectorial y generación aumentada por recuperación.

Su finalidad es comprobar cómo MongoDB puede gestionar simultáneamente datos académicos estructurados, documentos semiestructurados, embeddings y resultados de consultas, utilizando distintas estrategias de recuperación para responder preguntas sobre un dominio universitario ficticio.