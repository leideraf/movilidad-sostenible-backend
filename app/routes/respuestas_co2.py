from app.utils.calculo_emision_co2 import calcular_promedios
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.respuestas_co2 import RespuestasCO2
from app.models.formulario import Formulario
from app.models.tipo_transporte import TipoTransporte
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
from app.utils.calculo_distancia import calcular_distancia_con_velocidad_transporte
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/respuestas-co2", tags=["Respuestas CO2"])

# ============================================
# SCHEMAS
# ============================================
class RespuestasCO2Create(BaseModel):
    id_pregunta: int
    tipo_transporte: int
    uso_veces_por_semana: int
    viajes_por_dia: Optional[int] = None
    tiempo_promedio_casa_trabajo: float  # En minutos

class RespuestasCO2Update(BaseModel):
    tipo_transporte: Optional[int] = None
    uso_veces_por_semana: Optional[int] = None
    viajes_por_dia: Optional[int] = None
    tiempo_promedio_casa_trabajo: Optional[float] = None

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
# POST: Crear respuesta (COLABORADOR)
# ============================================
@router.post("/crear")
def crear_respuesta(
    payload: RespuestasCO2Create,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ➕ CREAR NUEVA RESPUESTA (COLABORADOR)
    
    Body:
    {
        "id_pregunta": 1,
        "tipo_transporte": 2,
        "uso_veces_por_semana": 5,
        "viajes_por_dia": 2,
        "tiempo_promedio_casa_trabajo": 30
    }
    
    La distancia se calcula automáticamente usando:
    Distancia = Velocidad del transporte × Tiempo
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
        
        # Verificar que sea colaborador
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        # Verificar que la pregunta exista
        pregunta = db.query(Formulario).filter(Formulario.id == payload.id_pregunta).first()
        
        if not pregunta:
            raise HTTPException(status_code=404, detail="Pregunta no encontrada")
        
        # Verificar que el tipo de transporte exista
        transporte = db.query(TipoTransporte).filter(TipoTransporte.id == payload.tipo_transporte).first()
        
        if not transporte:
            raise HTTPException(status_code=404, detail="Tipo de transporte no encontrado")
        
        # Calcular distancia automáticamente
        velocidad_promedio = transporte.velocidad_promedio if transporte.velocidad_promedio else 15
        distancia_calculada = calcular_distancia_con_velocidad_transporte(
            payload.tiempo_promedio_casa_trabajo,
            velocidad_promedio
        )
        
        # Crear respuesta
        nueva_respuesta = RespuestasCO2(
            usuario_id=user_id,
            id_pregunta=payload.id_pregunta,
            tipo_transporte=payload.tipo_transporte,
            uso_veces_por_semana=payload.uso_veces_por_semana,
            viajes_por_dia=payload.viajes_por_dia,
            tiempo_promedio_casa_trabajo=payload.tiempo_promedio_casa_trabajo,
            distancia_casa_trabajo=distancia_calculada
        )
        
        db.add(nueva_respuesta)
        db.commit()
        db.refresh(nueva_respuesta)
        
        return {
            "success": True,
            "message": "Respuesta creada correctamente",
            "data": {
                "id": nueva_respuesta.id,
                "usuario_id": nueva_respuesta.usuario_id,
                "id_pregunta": nueva_respuesta.id_pregunta,
                "tipo_transporte": nueva_respuesta.tipo_transporte,
                "uso_veces_por_semana": nueva_respuesta.uso_veces_por_semana,
                "viajes_por_dia": nueva_respuesta.viajes_por_dia,
                "tiempo_promedio_casa_trabajo": nueva_respuesta.tiempo_promedio_casa_trabajo,
                "distancia_casa_trabajo": nueva_respuesta.distancia_casa_trabajo,
                "creado_en": nueva_respuesta.creado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al crear respuesta")

# ============================================
# GET: Ver mis respuestas (COLABORADOR)
# ============================================
from app.utils.calculo_emision_co2 import calcular_promedios
from app.models.tipo_transporte import TipoTransporte

@router.get("/mis-respuestas")
def mis_respuestas(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 VER MIS RESPUESTAS (COLABORADOR)
    
    Retorna todas las respuestas del usuario junto con
    la emisión diaria, semanal y mensual, además del promedio global.
    """
    try:
        # 🛡️ Validar token
        if not token:
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = int(payload.get("sub"))

        # 👤 Verificar usuario
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")

        # 📋 Obtener respuestas del usuario
        respuestas = db.query(RespuestasCO2).filter(
            RespuestasCO2.usuario_id == user_id
        ).all()

        # 🚗 Obtener tipos de transporte (para emisiones por km)
        transportes = db.query(TipoTransporte).all()
        transportes_dict = {t.id: t.emision_co2 for t in transportes}

        # ⚙️ Calcular emisiones individuales y promedio
        resultado = calcular_promedios(respuestas, transportes_dict)

        return {
            "success": True,
            "total": len(respuestas),
            "promedio": resultado["promedio"],  # 🌿 Emisión promedio global
            "data": resultado["detalle"],       # 📊 Detalle por cada cuestionario
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error en /mis-respuestas: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener respuestas")


# ============================================
# GET: Ver todas las respuestas (ADMIN ONLY)
# ============================================
@router.get("/listar-todas")
def listar_todas_respuestas(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 VER TODAS LAS RESPUESTAS (ADMIN ONLY)
    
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
            raise HTTPException(status_code=403, detail="Solo administradores pueden ver todas las respuestas")
        
        respuestas = db.query(RespuestasCO2).all()
        
        return {
            "success": True,
            "total": len(respuestas),
            "data": [
                {
                    "id": r.id,
                    "usuario_id": r.usuario_id,
                    "id_pregunta": r.id_pregunta,
                    "tipo_transporte": r.tipo_transporte,
                    "uso_veces_por_semana": r.uso_veces_por_semana,
                    "viajes_por_dia": r.viajes_por_dia,
                    "tiempo_promedio_casa_trabajo": r.tiempo_promedio_casa_trabajo,
                    "distancia_casa_trabajo": r.distancia_casa_trabajo,
                    "creado_en": r.creado_en,
                    "actualizado_en": r.actualizado_en,
                }
                for r in respuestas
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar respuestas")

# ============================================
# GET: Obtener una respuesta específica
# ============================================
@router.get("/{respuesta_id}")
def obtener_respuesta(
    respuesta_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER UNA RESPUESTA ESPECÍFICA
    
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
        
        respuesta = db.query(RespuestasCO2).filter(RespuestasCO2.id == respuesta_id).first()
        
        if not respuesta:
            raise HTTPException(status_code=404, detail="Respuesta no encontrada")
        
        # Si es colaborador, solo puede ver sus propias respuestas
        if usuario.rol == RolEnum.COLABORADOR and respuesta.usuario_id != user_id:
            raise HTTPException(status_code=403, detail="No puedes ver respuestas de otros usuarios")
        
        return {
            "success": True,
            "data": {
                "id": respuesta.id,
                "usuario_id": respuesta.usuario_id,
                "id_pregunta": respuesta.id_pregunta,
                "tipo_transporte": respuesta.tipo_transporte,
                "uso_veces_por_semana": respuesta.uso_veces_por_semana,
                "viajes_por_dia": respuesta.viajes_por_dia,
                "tiempo_promedio_casa_trabajo": respuesta.tiempo_promedio_casa_trabajo,
                "distancia_casa_trabajo": respuesta.distancia_casa_trabajo,
                "creado_en": respuesta.creado_en,
                "actualizado_en": respuesta.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener respuesta")

# ============================================
# PUT: Actualizar respuesta (COLABORADOR)
# ============================================
@router.put("/{respuesta_id}")
def actualizar_respuesta(
    respuesta_id: int,
    payload: RespuestasCO2Update,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ✏️ ACTUALIZAR RESPUESTA (COLABORADOR)
    
    Parámetro: token (JWT)
    
    La distancia se recalcula automáticamente si cambia el tipo_transporte 
    o el tiempo_promedio_casa_trabajo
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
        
        # Verificar que el usuario exista
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        respuesta = db.query(RespuestasCO2).filter(RespuestasCO2.id == respuesta_id).first()
        
        if not respuesta:
            raise HTTPException(status_code=404, detail="Respuesta no encontrada")
        
        # Solo el propietario o admin puede actualizar
        if usuario.rol == RolEnum.COLABORADOR and respuesta.usuario_id != user_id:
            raise HTTPException(status_code=403, detail="No puedes actualizar respuestas de otros usuarios")
        
        # Actualizar campos
        if payload.tipo_transporte:
            transporte = db.query(TipoTransporte).filter(TipoTransporte.id == payload.tipo_transporte).first()
            
            if not transporte:
                raise HTTPException(status_code=404, detail="Tipo de transporte no encontrado")
            
            respuesta.tipo_transporte = payload.tipo_transporte
        
        if payload.uso_veces_por_semana is not None:
            respuesta.uso_veces_por_semana = payload.uso_veces_por_semana
        
        if payload.viajes_por_dia is not None:
            respuesta.viajes_por_dia = payload.viajes_por_dia
        
        if payload.tiempo_promedio_casa_trabajo is not None:
            respuesta.tiempo_promedio_casa_trabajo = payload.tiempo_promedio_casa_trabajo
        
        # Recalcular distancia si cambió el tiempo o el transporte
        transporte = db.query(TipoTransporte).filter(TipoTransporte.id == respuesta.tipo_transporte).first()
        velocidad_promedio = transporte.velocidad_promedio if transporte and transporte.velocidad_promedio else 15
        respuesta.distancia_casa_trabajo = calcular_distancia_con_velocidad_transporte(
            respuesta.tiempo_promedio_casa_trabajo,
            velocidad_promedio
        )
        
        db.commit()
        db.refresh(respuesta)
        
        return {
            "success": True,
            "message": "Respuesta actualizada correctamente",
            "data": {
                "id": respuesta.id,
                "usuario_id": respuesta.usuario_id,
                "id_pregunta": respuesta.id_pregunta,
                "tipo_transporte": respuesta.tipo_transporte,
                "uso_veces_por_semana": respuesta.uso_veces_por_semana,
                "viajes_por_dia": respuesta.viajes_por_dia,
                "tiempo_promedio_casa_trabajo": respuesta.tiempo_promedio_casa_trabajo,
                "distancia_casa_trabajo": respuesta.distancia_casa_trabajo,
                "actualizado_en": respuesta.actualizado_en,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar respuesta")

# ============================================
# DELETE: Eliminar respuesta (COLABORADOR)
# ============================================
@router.delete("/{respuesta_id}")
def eliminar_respuesta(
    respuesta_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ❌ ELIMINAR RESPUESTA (COLABORADOR)
    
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
        
        respuesta = db.query(RespuestasCO2).filter(RespuestasCO2.id == respuesta_id).first()
        
        if not respuesta:
            raise HTTPException(status_code=404, detail="Respuesta no encontrada")
        
        # Solo el propietario o admin puede eliminar
        if usuario.rol == RolEnum.COLABORADOR and respuesta.usuario_id != user_id:
            raise HTTPException(status_code=403, detail="No puedes eliminar respuestas de otros usuarios")
        
        db.delete(respuesta)
        db.commit()
        
        return {
            "success": True,
            "message": "Respuesta eliminada correctamente"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar respuesta")