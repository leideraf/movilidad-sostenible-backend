from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime
from app.config.connection import get_db
from app.models.puntos import Puntos
from app.models.rutas import Ruta
from app.models.transporte_sostenible import TransporteSostenible  # ✅ corregido
from app.services.adminService import decode_token

router = APIRouter(prefix="/puntos", tags=["Puntos"])


# ============================================
# Helper: obtener usuario desde token
# ============================================
def get_current_user(token: str = Query(..., description="JWT token")):
    """Obtiene el ID del usuario desde el token JWT"""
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
        print(f"❌ Error al validar token: {e}")
        raise HTTPException(status_code=401, detail="Token inválido")


# ============================================
# POST: Registrar puntos de una ruta
# ============================================
@router.post("/registrar")
def registrar_puntos(
    id_ruta: int = Query(..., description="ID de la ruta finalizada"),
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🎯 Registra puntos obtenidos al completar una ruta.
    Calcula los puntos automáticamente desde el transporte sostenible usado.
    """
    try:
        user_id = get_current_user(token)

        # 🚲 Buscar la ruta y el transporte asociado
        ruta = db.query(Ruta).filter(Ruta.id == id_ruta, Ruta.usuario_id == user_id).first()
        if not ruta:
            raise HTTPException(status_code=404, detail="Ruta no encontrada para el usuario")

        transporte = db.query(TransporteSostenible).filter(TransporteSostenible.id == ruta.transporte).first()
        if not transporte:
            raise HTTPException(status_code=404, detail="Transporte sostenible no encontrado")

        puntos_transporte = transporte.puntos or 0  # ✅ Ahora sí existe

        # 🧮 Crear registro de puntos
        nuevo_punto = Puntos(
            id_usuario=user_id,
            id_ruta=id_ruta,
            cantidad_puntos=puntos_transporte
        )

        db.add(nuevo_punto)
        db.commit()
        db.refresh(nuevo_punto)

        return {
            "success": True,
            "message": f"Puntos registrados correctamente ({puntos_transporte} puntos).",
            "data": {
                "id": nuevo_punto.id,
                "usuario_id": nuevo_punto.id_usuario,
                "ruta_id": nuevo_punto.id_ruta,
                "cantidad_puntos": nuevo_punto.cantidad_puntos,
                "fecha": nuevo_punto.fecha.isoformat(),
            },
        }

    except Exception as e:
        db.rollback()
        print(f"❌ Error al registrar puntos: {e}")
        raise HTTPException(status_code=500, detail="Error al registrar puntos.")


# ============================================
# GET: Listar puntos de un usuario
# ============================================
@router.get("/listar")
def listar_puntos(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 Lista todos los registros de puntos de un usuario.
    """
    try:
        user_id = get_current_user(token)
        puntos = db.query(Puntos).filter(Puntos.id_usuario == user_id).order_by(Puntos.fecha.desc()).all()

        return {
            "success": True,
            "total": len(puntos),
            "data": [
                {
                    "id": p.id,
                    "id_usuario": p.id_usuario,
                    "id_ruta": p.id_ruta,
                    "cantidad_puntos": p.cantidad_puntos,
                    "fecha": p.fecha.isoformat(),
                }
                for p in puntos
            ],
        }

    except Exception as e:
        print(f"❌ Error al listar puntos: {e}")
        raise HTTPException(status_code=500, detail="Error al listar puntos.")


# ============================================
# GET: Total de puntos acumulados
# ============================================
@router.get("/total")
def total_puntos(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🧮 Retorna el total de puntos acumulados (suma de la columna cantidad_puntos).
    """
    try:
        user_id = get_current_user(token)
        total = db.query(Puntos).filter(Puntos.id_usuario == user_id).with_entities(Puntos.cantidad_puntos).all()

        total_puntos = sum(p[0] for p in total)

        return {"success": True, "usuario_id": user_id, "total_puntos": total_puntos}

    except Exception as e:
        print(f"❌ Error al calcular total de puntos: {e}")
        raise HTTPException(status_code=500, detail="Error al calcular total de puntos.")


# ============================================
# GET: Datos totales de puntos
# ============================================
@router.get("/datos_totales")
def obtener_datos_totales_puntos(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ⭐ OBTENER DATOS TOTALES DE PUNTOS
    Retorna promedio, total y cantidad de rutas (registros de puntos).
    """
    try:
        user_id = get_current_user(token)

        puntos = db.query(Puntos).filter(Puntos.id_usuario == user_id).all()
        if not puntos:
            return {"success": True, "data": {"promedio": 0, "total": 0, "rutas": 0}}

        total_puntos = sum(p.cantidad_puntos for p in puntos)
        total_registros = len(puntos)
        promedio_puntos = total_puntos / total_registros

        return {
            "success": True,
            "data": {
                "promedio": round(promedio_puntos, 2),
                "total": round(total_puntos, 2),
                "rutas": total_registros,
            },
        }

    except Exception as e:
        print(f"❌ Error en /puntos/datos_totales: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener datos totales de puntos")
