from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.transporte_sostenible import TransporteSostenible
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/admin/transporte", tags=["Admin Transporte Sostenible"])

# ============================================
# SCHEMAS
# ============================================
class TransporteSostenibleCreate(BaseModel):
    nombre: str
    puntos: float
    emision_co2: Optional[float] = None

class TransporteSostenibleUpdate(BaseModel):
    nombre: Optional[str] = None
    puntos: Optional[float] = None
    emision_co2: Optional[float] = None

# ============================================
# HELPER: Verificar que sea admin
# ============================================
def verify_admin(token: str):
    """Verifica que el token sea de admin"""
    if not token:
        raise HTTPException(status_code=401, detail="Token no proporcionado")
    
    try:
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload.get("sub"))
        return user_id
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=401, detail="Token inválido")

# ============================================
# POST: Crear transporte sostenible
# ============================================
@router.post("/crear")
def crear_transporte_sostenible(
    payload: TransporteSostenibleCreate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ➕ CREAR NUEVO TRANSPORTE SOSTENIBLE (ADMIN ONLY)
    
    Body:
    {
        "nombre": "Bicicleta",
        "puntos": 10.0,
        "emision_co2": 0
    }
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
        # Verificar que no exista ya
        existente = db.query(TransporteSostenible).filter(
            TransporteSostenible.nombre == payload.nombre
        ).first()
        
        if existente:
            raise HTTPException(status_code=400, detail="Este transporte sostenible ya existe")
        
        nuevo_transporte = TransporteSostenible(
            nombre=payload.nombre,
            puntos=payload.puntos,
            emision_co2=payload.emision_co2
        )
        
        db.add(nuevo_transporte)
        db.commit()
        db.refresh(nuevo_transporte)
        
        return {
            "success": True,
            "message": "Transporte sostenible creado correctamente",
            "data": {
                "id": nuevo_transporte.id,
                "nombre": nuevo_transporte.nombre,
                "puntos": nuevo_transporte.puntos,
                "emision_co2": nuevo_transporte.emision_co2,
                "created_at": nuevo_transporte.created_at,
                "updated_at": nuevo_transporte.updated_at,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al crear transporte sostenible")

# ============================================
# GET: Listar todos los transportes sostenibles
# ============================================
@router.get("/listar")
def listar_transportes_sostenibles(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 LISTAR TODOS LOS TRANSPORTES SOSTENIBLES (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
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
                    "created_at": t.created_at,
                    "updated_at": t.updated_at,
                }
                for t in transportes
            ]
        }
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar transportes sostenibles")

# ============================================
# GET: Obtener un transporte específico
# ============================================
@router.get("/{transporte_id}")
def obtener_transporte_sostenible(
    transporte_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER UN TRANSPORTE ESPECÍFICO (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
        transporte = db.query(TransporteSostenible).filter(
            TransporteSostenible.id == transporte_id
        ).first()
        
        if not transporte:
            raise HTTPException(status_code=404, detail="Transporte sostenible no encontrado")
        
        return {
            "success": True,
            "data": {
                "id": transporte.id,
                "nombre": transporte.nombre,
                "puntos": transporte.puntos,
                "emision_co2": transporte.emision_co2,
                "created_at": transporte.created_at,
                "updated_at": transporte.updated_at,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener transporte sostenible")

# ============================================
# PUT: Actualizar transporte sostenible
# ============================================
@router.put("/{transporte_id}")
def actualizar_transporte_sostenible(
    transporte_id: int,
    payload: TransporteSostenibleUpdate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ✏️ ACTUALIZAR TRANSPORTE SOSTENIBLE (ADMIN ONLY)
    
    Parámetro: token (JWT)
    Body:
    {
        "nombre": "Bicicleta Eléctrica",
        "puntos": 15.0,
        "emision_co2": 0.02
    }
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
        transporte = db.query(TransporteSostenible).filter(
            TransporteSostenible.id == transporte_id
        ).first()
        
        if not transporte:
            raise HTTPException(status_code=404, detail="Transporte sostenible no encontrado")
        
        # Actualizar campos
        if payload.nombre:
            transporte.nombre = payload.nombre
        if payload.puntos is not None:
            transporte.puntos = payload.puntos
        if payload.emision_co2 is not None:
            transporte.emision_co2 = payload.emision_co2
        
        db.commit()
        db.refresh(transporte)
        
        return {
            "success": True,
            "message": "Transporte sostenible actualizado correctamente",
            "data": {
                "id": transporte.id,
                "nombre": transporte.nombre,
                "puntos": transporte.puntos,
                "emision_co2": transporte.emision_co2,
                "created_at": transporte.created_at,
                "updated_at": transporte.updated_at,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar transporte sostenible")

# ============================================
# DELETE: Eliminar transporte sostenible
# ============================================
@router.delete("/{transporte_id}")
def eliminar_transporte_sostenible(
    transporte_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ❌ ELIMINAR TRANSPORTE SOSTENIBLE (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
        transporte = db.query(TransporteSostenible).filter(
            TransporteSostenible.id == transporte_id
        ).first()
        
        if not transporte:
            raise HTTPException(status_code=404, detail="Transporte sostenible no encontrado")
        
        db.delete(transporte)
        db.commit()
        
        return {
            "success": True,
            "message": "Transporte sostenible eliminado correctamente"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar transporte sostenible")

# ============================================
# GET: Obtener rutas de un colaborador (ADMIN)
# ============================================
@router.get("/rutas/colaborador/{colaborador_id}")
def obtener_rutas_colaborador(
    colaborador_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🛣️ OBTENER TODAS LAS RUTAS DE UN COLABORADOR (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    # Verificar admin
    user_id = verify_admin(token)
    admin = db.query(Usuario).filter(Usuario.id == user_id).first()
    
    if not admin or admin.rol != RolEnum.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
    
    try:
        from app.models.rutas import Ruta
        
        # Verificar que el colaborador exista
        colaborador = db.query(Usuario).filter(Usuario.id == colaborador_id).first()
        if not colaborador:
            raise HTTPException(status_code=404, detail="Colaborador no encontrado")
        
        rutas = db.query(Ruta).filter(Ruta.usuario_id == colaborador_id).all()
        
        return {
            "success": True,
            "colaborador": {
                "id": colaborador.id,
                "nombre": colaborador.nombre,
                "correo": colaborador.correo,
            },
            "total_rutas": len(rutas),
            "data": [
                {
                    "id": r.id,
                    "fecha": r.fecha,
                    "hora": r.hora,
                    "transporte": r.transporte,
                    "tiempo": r.tiempo,
                    "distancia": r.distancia,
                    "creado_en": r.creado_en,
                }
                for r in rutas
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener rutas del colaborador")