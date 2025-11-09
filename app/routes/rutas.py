from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.rutas import Ruta
from app.models.transporte_sostenible import TransporteSostenible
from app.services.adminService import decode_token
from app.utils.calculo_ahorro_co2 import calcular_y_guardar_ahorro_desde_ruta  # ✅ NUEVO
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date

router = APIRouter(prefix="/rutas", tags=["Rutas"])

# ============================================
# SCHEMAS
# ============================================
class RutaCreate(BaseModel):
    fecha: str  # Formato: YYYY-MM-DD
    hora: str   # HH:MM
    transporte: int
    tiempo: int
    distancia: float


class RutaUpdate(BaseModel):
    fecha: Optional[str] = None
    hora: Optional[str] = None
    transporte: Optional[int] = None
    tiempo: Optional[int] = None
    distancia: Optional[float] = None


# ============================================
# HELPER: Obtener usuario desde el token
# ============================================
def get_current_user(token: str = Query(..., description="JWT token")):
    """Obtiene el ID del usuario desde el token"""
    if not token:
        raise HTTPException(status_code=401, detail="Token no proporcionado")

    try:
        if token.startswith("Bearer "):
            token = token[7:]

        payload = decode_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")

        user_id = int(payload.get("sub"))
        if not user_id:
            raise HTTPException(status_code=401, detail="Usuario no identificado")

        return user_id
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=401, detail="Token inválido")


# ============================================
# HELPER: Convertir string a date
# ============================================
def parse_fecha(fecha_str: str) -> date:
    try:
        return datetime.strptime(fecha_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido (YYYY-MM-DD)")


# ============================================
# POST: Crear una ruta
# ============================================
@router.post("/crear")
def crear_ruta(
    payload: RutaCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    🚲 Crea una nueva ruta y actualiza automáticamente el ahorro de CO₂
    """
    try:
        fecha_obj = parse_fecha(payload.fecha)
        transporte = db.query(TransporteSostenible).filter(
            TransporteSostenible.id == payload.transporte
        ).first()

        if not transporte:
            raise HTTPException(status_code=404, detail="Transporte sostenible no encontrado")

        nueva_ruta = Ruta(
            usuario_id=user_id,
            fecha=fecha_obj,
            hora=payload.hora,
            transporte=payload.transporte,
            tiempo=payload.tiempo,
            distancia=payload.distancia
        )

        db.add(nueva_ruta)
        db.commit()
        db.refresh(nueva_ruta)

        # ✅ Calcular automáticamente el ahorro CO₂ al crear la ruta
        calcular_y_guardar_ahorro_desde_ruta(user_id, nueva_ruta.id, db)

        return {
            "success": True,
            "message": "Ruta creada y ahorro CO₂ actualizado correctamente",
            "data": {
                "id": nueva_ruta.id,
                "usuario_id": nueva_ruta.usuario_id,
                "fecha": nueva_ruta.fecha.isoformat(),
                "hora": nueva_ruta.hora,
                "transporte": nueva_ruta.transporte,
                "tiempo": nueva_ruta.tiempo,
                "distancia": nueva_ruta.distancia,
                "creado_en": nueva_ruta.creado_en.isoformat(),
            }
        }

    except Exception as e:
        db.rollback()
        print(f"❌ Error al crear ruta: {e}")
        raise HTTPException(status_code=500, detail="Error al crear ruta")


# ============================================
# GET: Listar rutas con filtro opcional
# ============================================
@router.get("/listar_usuario")
def listar_rutas_usuario(
    token: str = Query(..., description="JWT token"),
    desde: Optional[str] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    hasta: Optional[str] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    📅 LISTAR RUTAS CON FILTRO OPCIONAL POR FECHAS
    """
    try:
        user_id = get_current_user(token)
        query = db.query(Ruta).filter(Ruta.usuario_id == user_id)

        if desde:
            desde_date = parse_fecha(desde)
            query = query.filter(Ruta.fecha >= desde_date)

        if hasta:
            hasta_date = parse_fecha(hasta)
            query = query.filter(Ruta.fecha <= hasta_date)

        rutas = query.order_by(Ruta.fecha.desc()).all()

        return {
            "success": True,
            "total": len(rutas),
            "data": [
                {
                    "id": r.id,
                    "usuario_id": r.usuario_id,
                    "fecha": r.fecha.isoformat(),
                    "hora": r.hora,
                    "transporte": r.transporte,
                    "tiempo": r.tiempo,
                    "distancia": r.distancia,
                    "creado_en": r.creado_en.isoformat(),
                }
                for r in rutas
            ]
        }
    except Exception as e:
        print(f"❌ Error al listar rutas: {e}")
        raise HTTPException(status_code=500, detail="Error interno al listar rutas")


# ============================================
# GET: Última ruta
# ============================================
@router.get("/ultima")
def obtener_ultima_ruta(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        ultima = (
            db.query(Ruta)
            .filter(Ruta.usuario_id == user_id)
            .order_by(Ruta.id.desc())
            .first()
        )
        if not ultima:
            raise HTTPException(status_code=404, detail="No se encontraron rutas")
        return {
            "success": True,
            "message": "Última ruta obtenida correctamente",
            "data": {
                "id": ultima.id,
                "usuario_id": ultima.usuario_id,
                "fecha": ultima.fecha.isoformat(),
                "hora": ultima.hora,
                "transporte": ultima.transporte,
                "tiempo": ultima.tiempo,
                "distancia": ultima.distancia,
            },
        }
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener última ruta")


# ============================================
# GET: Datos totales (distancia, tiempo, rutas)
# ============================================
@router.get("/datos_totales")
def obtener_datos_totales_rutas(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📊 OBTENER DATOS TOTALES DE RUTAS (distancia, tiempo, número de rutas)
    Retorna distancia promedio, distancia total, tiempo promedio, tiempo total y total de rutas.
    """
    try:
        user_id = get_current_user(token)

        rutas = db.query(Ruta).filter(Ruta.usuario_id == user_id).all()
        if not rutas:
            return {
                "success": True,
                "data": {
                    "rutas": 0,
                    "distancia_promedio": 0,
                    "distancia_total": 0,
                    "tiempo_promedio": 0,
                    "tiempo_total": 0,
                }
            }

        total_distancia = sum(float(r.distancia or 0) for r in rutas)
        total_tiempo = sum(int(r.tiempo or 0) for r in rutas)
        total_rutas = len(rutas)

        distancia_promedio = total_distancia / total_rutas if total_rutas else 0
        tiempo_promedio = total_tiempo / total_rutas if total_rutas else 0

        return {
            "success": True,
            "data": {
                "rutas": total_rutas,
                "distancia_promedio": round(distancia_promedio, 2),  # km
                "distancia_total": round(total_distancia, 2),        # km
                "tiempo_promedio": round(tiempo_promedio, 2),        # min
                "tiempo_total": round(total_tiempo, 2),              # min
            },
        }

    except Exception as e:
        print(f"❌ Error en /rutas/datos_totales: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener datos totales de rutas")
