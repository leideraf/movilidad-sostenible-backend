from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.tipo_transporte import TipoTransporte, TipoCombustibleEnum
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/tipo-transporte", tags=["Tipo Transporte"])

# ============================================
# SCHEMAS
# ============================================
class TipoTransporteCreate(BaseModel):
    tipo_transporte: str
    tipo_combustible: str = "no_aplica"
    emision_co2: Optional[float] = None
    velocidad_promedio: Optional[float] = None

class TipoTransporteUpdate(BaseModel):
    tipo_transporte: Optional[str] = None
    tipo_combustible: Optional[str] = None
    emision_co2: Optional[float] = None
    velocidad_promedio: Optional[float] = None

# ============================================
# HELPER: Obtener usuario del token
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
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=401, detail="Token inválido")

# ============================================
# POST: Crear tipo de transporte (ADMIN ONLY)
# ============================================
@router.post("/crear")
def crear_tipo_transporte(
    payload: TipoTransporteCreate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ➕ CREAR NUEVO TIPO DE TRANSPORTE (ADMIN ONLY)
    
    Body:
    {
        "tipo_transporte": "Auto",
        "tipo_combustible": "gasolina",
        "emision_co2": 0.25,
        "velocidad_promedio": 60.0
    }
    
    Tipos de combustible: gasolina, diesel, electrico, hibrido, no_aplica
    """
    try:
        print("📝 Iniciando creación de tipo de transporte...")
        print(f"   Payload recibido: {payload}")
        print(f"   Token recibido: {token[:20] if token else 'None'}...")
        
        # ✅ Validar token
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        # Extraer token si viene con "Bearer"
        if token.startswith("Bearer "):
            token = token[7:]
        
        # Decodificar token
        payload_token = decode_token(token)
        
        if payload_token is None:
            raise HTTPException(status_code=401, detail="Token inválido o expirado")
        
        # Obtener user_id del token
        user_id_str = payload_token.get("sub")
        print(f"   User ID del token: {user_id_str}")
        
        if not user_id_str:
            raise HTTPException(status_code=401, detail="Token sin información de usuario")
        
        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError):
            raise HTTPException(status_code=401, detail="User ID inválido en token")
        
        # ✅ Verificar que sea admin
        print(f"🔍 Buscando usuario con ID: {user_id}")
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            print(f"❌ Usuario no encontrado: {user_id}")
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        print(f"   Usuario encontrado: {admin.nombre}, Rol: {admin.rol}")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden crear tipos de transporte")
        
        # ✅ Validar que el tipo de transporte no esté vacío
        if not payload.tipo_transporte or len(payload.tipo_transporte.strip()) == 0:
            raise HTTPException(status_code=400, detail="El tipo de transporte no puede estar vacío")
        
        # ✅ Validar tipo de combustible
        print(f"🔥 Validando combustible: {payload.tipo_combustible}")
        
        combustibles_validos = ["gasolina", "diesel", "electrico", "hibrido", "no_aplica"]
        
        if payload.tipo_combustible not in combustibles_validos:
            raise HTTPException(
                status_code=400, 
                detail=f"Tipo de combustible inválido. Use uno de: {', '.join(combustibles_validos)}"
            )
        
        # ✅ Validar valores numéricos (solo si no son None)
        if payload.emision_co2 is not None and payload.emision_co2 < 0:
            raise HTTPException(status_code=400, detail="Emisión CO2 no puede ser negativa")
        
        if payload.velocidad_promedio is not None and payload.velocidad_promedio < 0:
            raise HTTPException(status_code=400, detail="Velocidad promedio no puede ser negativa")
        
        # ✅ Verificar que no exista un tipo de transporte con el mismo nombre
        tipo_existente = db.query(TipoTransporte).filter(
            TipoTransporte.tipo_transporte.ilike(payload.tipo_transporte)
        ).first()
        
        if tipo_existente:
            raise HTTPException(status_code=400, detail=f"Ya existe un tipo de transporte llamado '{payload.tipo_transporte}'")
        
        # ✅ Crear tipo de transporte
        print("📦 Creando nuevo tipo de transporte...")
        
        nuevo_tipo = TipoTransporte(
            tipo_transporte=payload.tipo_transporte.strip(),
            tipo_combustible=payload.tipo_combustible,
            emision_co2=payload.emision_co2,
            velocidad_promedio=payload.velocidad_promedio
        )
        
        print(f"   Tipo: {nuevo_tipo.tipo_transporte}")
        print(f"   Combustible: {nuevo_tipo.tipo_combustible}")
        print(f"   CO2: {nuevo_tipo.emision_co2}")
        print(f"   Velocidad: {nuevo_tipo.velocidad_promedio}")
        
        db.add(nuevo_tipo)
        db.commit()
        db.refresh(nuevo_tipo)
        
        print(f"✅ Tipo de transporte creado exitosamente con ID: {nuevo_tipo.id}")
        
        return {
            "success": True,
            "message": "Tipo de transporte creado correctamente",
            "data": {
                "id": nuevo_tipo.id,
                "tipo_transporte": nuevo_tipo.tipo_transporte,
                "tipo_combustible": nuevo_tipo.tipo_combustible,
                "emision_co2": nuevo_tipo.emision_co2,
                "velocidad_promedio": nuevo_tipo.velocidad_promedio,
                "creado_en": nuevo_tipo.creado_en.isoformat() if nuevo_tipo.creado_en else None,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error crítico: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error al crear tipo de transporte: {str(e)}")

# ============================================
# GET: Listar todos los tipos de transporte
# ============================================
@router.get("/listar")
def listar_tipos_transporte(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 LISTAR TODOS LOS TIPOS DE TRANSPORTE
    
    Disponible para: Admin y Colaboradores
    Parámetro: token (JWT)
    """
    try:
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload.get("sub"))
        
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        tipos = db.query(TipoTransporte).all()
        
        return {
            "success": True,
            "total": len(tipos),
            "data": [
                {
                    "id": t.id,
                    "tipo_transporte": t.tipo_transporte,
                    "tipo_combustible": t.tipo_combustible,
                    "emision_co2": t.emision_co2,
                    "velocidad_promedio": t.velocidad_promedio,
                    "creado_en": t.creado_en,
                    "actualizado_en": t.actualizado_en,
                }
                for t in tipos
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar tipos de transporte")

# ============================================
# GET: Obtener un tipo de transporte específico
# ============================================
@router.get("/{tipo_id}")
def obtener_tipo_transporte(
    tipo_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER UN TIPO DE TRANSPORTE ESPECÍFICO
    
    Disponible para: Admin y Colaboradores
    Parámetro: token (JWT)
    """
    try:
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload.get("sub"))
        
        # Verificar que el usuario exista
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        tipo = db.query(TipoTransporte).filter(TipoTransporte.id == tipo_id).first()
        
        if not tipo:
            raise HTTPException(status_code=404, detail="Tipo de transporte no encontrado")
        
        return {
            "success": True,
            "data": {
                "id": tipo.id,
                "tipo_transporte": tipo.tipo_transporte,
                "tipo_combustible": tipo.tipo_combustible,
                "emision_co2": tipo.emision_co2,
                "velocidad_promedio": tipo.velocidad_promedio,
                "creado_en": tipo.creado_en,
                "actualizado_en": tipo.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener tipo de transporte")

# ============================================
# PUT: Actualizar tipo de transporte (ADMIN ONLY)
# ============================================
@router.put("/{tipo_id}")
def actualizar_tipo_transporte(
    tipo_id: int,
    payload: TipoTransporteUpdate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ✏️ ACTUALIZAR TIPO DE TRANSPORTE (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    try:
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload_token = decode_token(token)
        
        if payload_token is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload_token.get("sub"))
        
        # Verificar que sea admin
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin or admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden actualizar tipos de transporte")
        
        tipo = db.query(TipoTransporte).filter(TipoTransporte.id == tipo_id).first()
        
        if not tipo:
            raise HTTPException(status_code=404, detail="Tipo de transporte no encontrado")
        
        # Actualizar campos
        if payload.tipo_transporte:
            tipo.tipo_transporte = payload.tipo_transporte
        
        if payload.tipo_combustible:
            combustibles_validos = ["gasolina", "diesel", "electrico", "hibrido", "no_aplica"]
            if payload.tipo_combustible not in combustibles_validos:
                raise HTTPException(status_code=400, detail="Tipo de combustible inválido. Use: gasolina, diesel, electrico, hibrido, no_aplica")
            tipo.tipo_combustible = payload.tipo_combustible
        
        if payload.emision_co2 is not None:
            tipo.emision_co2 = payload.emision_co2
        
        if payload.velocidad_promedio is not None:
            tipo.velocidad_promedio = payload.velocidad_promedio
        
        db.commit()
        db.refresh(tipo)
        
        return {
            "success": True,
            "message": "Tipo de transporte actualizado correctamente",
            "data": {
                "id": tipo.id,
                "tipo_transporte": tipo.tipo_transporte,
                "tipo_combustible": tipo.tipo_combustible,
                "emision_co2": tipo.emision_co2,
                "velocidad_promedio": tipo.velocidad_promedio,
                "actualizado_en": tipo.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar tipo de transporte")

# ============================================
# DELETE: Eliminar tipo de transporte (ADMIN ONLY)
# ============================================
@router.delete("/{tipo_id}")
def eliminar_tipo_transporte(
    tipo_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ❌ ELIMINAR TIPO DE TRANSPORTE (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    try:
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload.get("sub"))
        
        # Verificar que sea admin
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin or admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden eliminar tipos de transporte")
        
        tipo = db.query(TipoTransporte).filter(TipoTransporte.id == tipo_id).first()
        
        if not tipo:
            raise HTTPException(status_code=404, detail="Tipo de transporte no encontrado")
        
        db.delete(tipo)
        db.commit()
        
        return {
            "success": True,
            "message": "Tipo de transporte eliminado correctamente"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar tipo de transporte")