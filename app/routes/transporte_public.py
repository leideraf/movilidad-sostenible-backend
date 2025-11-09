# app/routes/transporte_public.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.transporte_sostenible import TransporteSostenible
from app.services.authService import decode_token

router = APIRouter(prefix="/transportes", tags=["Transportes Sostenibles"])

# ==============================================================
# GET: Listar transportes sostenibles (público autenticado)
# ==============================================================
@router.get("/")
def listar_transportes_publicos(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🚲 LISTAR TODOS LOS TIPOS DE TRANSPORTE SOSTENIBLE (COLABORADOR / USUARIO)

    - Cualquier usuario autenticado puede acceder.
    - No requiere rol de administrador.
    
    Ejemplo:
    GET /transportes/?token=XYZ123
    """
    # Verificar token
    if not token:
        raise HTTPException(status_code=401, detail="Token no proporcionado")

    try:
        if token.startswith("Bearer "):
            token = token[7:]

        payload = decode_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")

        # Obtener transportes
        transportes = db.query(TransporteSostenible).all()

        return {
            "success": True,
            "total": len(transportes),
            "data": [
                {
                    "id": t.id,
                    "nombre": t.nombre,
                    "puntos": t.puntos,
                    "emision_co2": t.emision_co2,
                }
                for t in transportes
            ],
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error al listar transportes públicos: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener transportes sostenibles")
