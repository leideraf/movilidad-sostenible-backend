from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.formulario import Formulario, CategoriaEnum
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/formulario", tags=["Formulario"])

# ============================================
# SCHEMAS
# ============================================
class FormularioCreate(BaseModel):
    pregunta: str
    categoria: str = "general"

class FormularioUpdate(BaseModel):
    pregunta: Optional[str] = None
    categoria: Optional[str] = None

class FormularioResponse(BaseModel):
    id: int
    pregunta: str
    categoria: str
    creado_en: str
    actualizado_en: str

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
# POST: Crear pregunta (ADMIN ONLY)
# ============================================
@router.post("/crear")
def crear_pregunta(
    payload: FormularioCreate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ➕ CREAR NUEVA PREGUNTA (ADMIN ONLY)
    
    Body:
    {
        "pregunta": "¿Cuál es tu medio de transporte favorito?",
        "categoria": "movilidad"
    }
    
    Categorías: movilidad, sostenibilidad, general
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
            raise HTTPException(status_code=403, detail="Solo administradores pueden crear preguntas")
        
        # Validar categoría
        try:
            categoria_enum = CategoriaEnum(payload.categoria)
        except ValueError:
            raise HTTPException(status_code=400, detail="Categoría inválida. Use: movilidad, sostenibilidad, general")
        
        # Crear pregunta
        nueva_pregunta = Formulario(
            pregunta=payload.pregunta,
            categoria=categoria_enum
        )
        
        db.add(nueva_pregunta)
        db.commit()
        db.refresh(nueva_pregunta)
        
        return {
            "success": True,
            "message": "Pregunta creada correctamente",
            "data": {
                "id": nueva_pregunta.id,
                "pregunta": nueva_pregunta.pregunta,
                "categoria": nueva_pregunta.categoria,
                "creado_en": nueva_pregunta.creado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al crear pregunta")

# ============================================
# GET: Listar todas las preguntas
# ============================================
@router.get("/listar")
def listar_preguntas(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 LISTAR TODAS LAS PREGUNTAS
    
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
        
        preguntas = db.query(Formulario).all()
        
        return {
            "success": True,
            "total": len(preguntas),
            "data": [
                {
                    "id": p.id,
                    "pregunta": p.pregunta,
                    "categoria": p.categoria,
                    "creado_en": p.creado_en,
                    "actualizado_en": p.actualizado_en,
                }
                for p in preguntas
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar preguntas")

# ============================================
# GET: Obtener una pregunta específica
# ============================================
@router.get("/{pregunta_id}")
def obtener_pregunta(
    pregunta_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER UNA PREGUNTA ESPECÍFICA
    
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
        
        pregunta = db.query(Formulario).filter(Formulario.id == pregunta_id).first()
        
        if not pregunta:
            raise HTTPException(status_code=404, detail="Pregunta no encontrada")
        
        return {
            "success": True,
            "data": {
                "id": pregunta.id,
                "pregunta": pregunta.pregunta,
                "categoria": pregunta.categoria,
                "creado_en": pregunta.creado_en,
                "actualizado_en": pregunta.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener pregunta")

# ============================================
# PUT: Actualizar pregunta (ADMIN ONLY)
# ============================================
@router.put("/{pregunta_id}")
def actualizar_pregunta(
    pregunta_id: int,
    payload: FormularioUpdate,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ✏️ ACTUALIZAR PREGUNTA (ADMIN ONLY)
    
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
            raise HTTPException(status_code=403, detail="Solo administradores pueden actualizar preguntas")
        
        pregunta = db.query(Formulario).filter(Formulario.id == pregunta_id).first()
        
        if not pregunta:
            raise HTTPException(status_code=404, detail="Pregunta no encontrada")
        
        # Actualizar campos
        if payload.pregunta:
            pregunta.pregunta = payload.pregunta
        
        if payload.categoria:
            try:
                categoria_enum = CategoriaEnum(payload.categoria)
                pregunta.categoria = categoria_enum
            except ValueError:
                raise HTTPException(status_code=400, detail="Categoría inválida. Use: movilidad, sostenibilidad, general")
        
        db.commit()
        db.refresh(pregunta)
        
        return {
            "success": True,
            "message": "Pregunta actualizada correctamente",
            "data": {
                "id": pregunta.id,
                "pregunta": pregunta.pregunta,
                "categoria": pregunta.categoria,
                "actualizado_en": pregunta.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar pregunta")

# ============================================
# DELETE: Eliminar pregunta (ADMIN ONLY)
# ============================================
from sqlalchemy.exc import IntegrityError

@router.delete("/{pregunta_id}")
def eliminar_pregunta(
    pregunta_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ❌ ELIMINAR PREGUNTA (ADMIN ONLY)
    """
    try:
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")

        if token.startswith("Bearer "):
            token = token[7:]

        # ✅ Manejo de errores al decodificar token
        try:
            payload = decode_token(token)
        except Exception as e:
            print("❌ Error decodificando token:", e)
            raise HTTPException(status_code=401, detail="Token inválido o expirado")

        user_id = int(payload.get("sub"))

        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not admin or getattr(admin, "rol", None) != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden eliminar preguntas")

        pregunta = db.query(Formulario).filter(Formulario.id == pregunta_id).first()
        if not pregunta:
            raise HTTPException(status_code=404, detail="Pregunta no encontrada")

        db.delete(pregunta)
        db.commit()

        return {"success": True, "message": "Pregunta eliminada correctamente"}

    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="No se puede eliminar: existen datos relacionados.")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error inesperado en eliminar_pregunta: {e}")
        raise HTTPException(status_code=500, detail="Error interno al eliminar pregunta")
