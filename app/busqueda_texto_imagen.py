"""Endpoint texto -> imagen para el RAG de Universidad Nova.
Reutiliza CLIP y el índice vector_index_img existentes.
"""
from datetime import datetime

from bson import ObjectId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .retrieval import images_by_text

router = APIRouter(tags=["Búsqueda multimodal"])


class BusquedaTextoImagen(BaseModel):
    descripcion: str = Field(
        min_length=3,
        description="Descripción de las imágenes que se desean recuperar",
        examples=["Diagrama académico sobre evaluación y calificaciones"],
    )
    k: int = Field(default=5, ge=1, le=20)


def serializar(valor):
    if isinstance(valor, ObjectId):
        return str(valor)
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, list):
        return [serializar(x) for x in valor]
    if isinstance(valor, dict):
        return {clave: serializar(v) for clave, v in valor.items()}
    return valor


@router.post("/images/search/text", summary="Buscar imágenes usando una descripción textual")
def buscar_imagenes_por_texto(body: BusquedaTextoImagen):
    try:
        resultados = images_by_text(body.descripcion, body.k)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Búsqueda de imágenes no disponible: {type(exc).__name__}",
        ) from exc
    return {
        "consulta": body.descripcion,
        "total": len(resultados),
        "resultados": serializar(resultados),
    }
