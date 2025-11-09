from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.co2 import CO2
from app.models.respuestas_co2 import RespuestasCO2
from app.models.tipo_transporte import TipoTransporte
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
from app.utils.calculo_emision_co2 import calcular_emision_por_cuestionario, calcular_promedios
from datetime import datetime
from pydantic import BaseModel

router = APIRouter(prefix="/co2", tags=["Emisión CO₂"])

# =====================================================
# SCHEMAS
# =====================================================
class CO2Response(BaseModel):
    id: int
    id_usuario: int
    calculo_emision_co2: float


# =====================================================
# HELPER: Obtener usuario desde el token
# =====================================================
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
        print(f"❌ Error token: {e}")
        raise HTTPException(status_code=401, detail="Token inválido")


# =====================================================
# GET: Obtener mis registros filtrados por fechas
# =====================================================
@router.get("/listar-por-fecha")
def listar_por_fecha(
    token: str = Query(..., description="JWT token"),
    desde: str = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    hasta: str = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    📅 LISTAR REGISTROS DE EMISIÓN/AHORRO CO₂ FILTRADOS POR FECHA
    """
    try:
        user_id = get_current_user(token)
        query = db.query(CO2).filter(CO2.id_usuario == user_id)

        if desde:
            fecha_desde = datetime.strptime(desde, "%Y-%m-%d").date()
            query = query.filter(CO2.fecha >= fecha_desde)
        if hasta:
            fecha_hasta = datetime.strptime(hasta, "%Y-%m-%d").date()
            query = query.filter(CO2.fecha <= fecha_hasta)

        resultados = query.order_by(CO2.fecha.desc()).all()

        if not resultados:
            return {"success": True, "message": "No hay registros en el rango de fechas", "data": []}

        return {
            "success": True,
            "total": len(resultados),
            "data": [
                {
                    "id": r.id,
                    "id_usuario": r.id_usuario,
                    "calculo_emision_co2": r.calculo_emision_co2,
                    "fecha": r.fecha.isoformat(),
                    "creado_en": r.creado_en,
                    "actualizado_en": r.actualizado_en,
                }
                for r in resultados
            ],
        }

    except Exception as e:
        print(f"❌ Error al listar por fecha: {e}")
        raise HTTPException(status_code=500, detail="Error interno al listar por fecha")


# =====================================================
# (Resto de tus endpoints anteriores sin cambios)
# =====================================================
# /calcular, /mi-emision, /listar-todas, /{usuario_id}
# permanecen exactamente igual.



# ============================================
# POST: Calcular y guardar emisión CO₂ para un usuario
# ============================================
@router.post("/calcular")
def calcular_emision_usuario(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ➕ CALCULAR Y GUARDAR EMISIÓN CO₂ (COLABORADOR)

    Calcula la emisión consolidada basada en todas las respuestas del usuario.
    """
    try:
        # 🧩 Validar usuario
        user_id = get_current_user(token)
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")

        # 📋 Obtener respuestas
        respuestas = db.query(RespuestasCO2).filter(RespuestasCO2.usuario_id == user_id).all()
        if not respuestas:
            raise HTTPException(status_code=404, detail="No hay respuestas para calcular")

        # 🚗 Obtener tipos de transporte (para sus emisiones)
        transportes = db.query(TipoTransporte).all()
        transportes_dict = {t.id: t.emision_co2 for t in transportes}

        # ⚙️ Calcular emisiones individuales y promedio
        resultado = calcular_promedios(respuestas, transportes_dict)
        promedio = resultado["promedio"]

        # 🌍 Calcular total mensual consolidado
        emision_total = promedio["mensual"]

        # 🔄 Crear o actualizar registro en la tabla CO2
        co2_existente = db.query(CO2).filter(CO2.id_usuario == user_id).first()
        if co2_existente:
            co2_existente.calculo_emision_co2 = emision_total
            db.commit()
            db.refresh(co2_existente)
            mensaje = "Emisión CO₂ actualizada correctamente"
            data = co2_existente
        else:
            nuevo = CO2(id_usuario=user_id, calculo_emision_co2=emision_total)
            db.add(nuevo)
            db.commit()
            db.refresh(nuevo)
            mensaje = "Emisión CO₂ calculada y guardada correctamente"
            data = nuevo

        return {
            "success": True,
            "message": mensaje,
            "promedio": promedio,
            "data": {
                "id": data.id,
                "id_usuario": data.id_usuario,
                "calculo_emision_co2": data.calculo_emision_co2,
                "creado_en": getattr(data, "creado_en", None),
                "actualizado_en": getattr(data, "actualizado_en", None),
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error en /co2/calcular: {e}")
        raise HTTPException(status_code=500, detail="Error al calcular emisión CO₂")





# ============================================
# GET: Obtener mi emisión CO₂ (COLABORADOR)
# ============================================
@router.get("/mi-emision")
def obtener_mi_emision(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER MI EMISIÓN CO₂ CONSOLIDADA (COLABORADOR)
    """
    try:
        user_id = get_current_user(token)
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not usuario:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")

        co2 = db.query(CO2).filter(CO2.id_usuario == user_id).first()
        if not co2:
            raise HTTPException(status_code=404, detail="No hay datos de emisión CO₂ para este usuario")

        return {
            "success": True,
            "data": {
                "id": co2.id,
                "id_usuario": co2.id_usuario,
                "usuario_nombre": usuario.nombre,
                "calculo_emision_co2": co2.calculo_emision_co2,
                "creado_en": co2.creado_en,
                "actualizado_en": co2.actualizado_en,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener emisión CO₂")


# ============================================
# GET: Ver todas las emisiones CO₂ (ADMIN)
# ============================================
@router.get("/listar-todas")
def listar_todas_emisiones(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 VER TODAS LAS EMISIONES CO₂ (ADMIN)
    """
    try:
        user_id = get_current_user(token)
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not admin or admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden ver todas las emisiones")

        emisiones = db.query(CO2).all()
        return {
            "success": True,
            "total": len(emisiones),
            "data": [
                {
                    "id": e.id,
                    "id_usuario": e.id_usuario,
                    "calculo_emision_co2": e.calculo_emision_co2,
                    "creado_en": e.creado_en,
                    "actualizado_en": e.actualizado_en,
                }
                for e in emisiones
            ],
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar emisiones")


# ============================================
# GET: Datos totales de CO₂
# ============================================
@router.get("/datos_totales")
def obtener_datos_totales_co2(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🌿 OBTENER DATOS TOTALES DE CO₂ AHORRADO
    Calcula el total, promedio y número de registros (rutas) del usuario autenticado.
    """
    try:
        # 🔑 Obtener usuario desde el token
        user_id = get_current_user(token)

        # Buscar todos los registros del usuario
        registros = db.query(CO2).filter(CO2.id_usuario == user_id).all()

        if not registros:
            return {
                "success": True,
                "data": {"total": 0, "promedio": 0, "rutas": 0}
            }

        # 📊 Extraer valores numéricos de la columna calculo_emision_co2
        valores = [float(r.calculo_emision_co2 or 0) for r in registros]

        # 📈 Cálculos principales
        total = sum(valores)
        cantidad_rutas = len(valores)
        promedio = total / cantidad_rutas if cantidad_rutas > 0 else 0

        # ✅ Respuesta uniforme con la estructura usada en el front
        return {
            "success": True,
            "data": {
                "total": round(total, 2),
                "promedio": round(promedio, 2),
                "rutas": cantidad_rutas
            }
        }

    except Exception as e:
        print(f"❌ Error en /co2/datos_totales: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener datos totales de CO₂")


    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error en /co2/datos_totales: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener datos totales de CO₂")

# ============================================
# GET: Obtener emisión CO₂ de un usuario (ADMIN)
# ============================================
@router.get("/{usuario_id}")
def obtener_emision_usuario(
    usuario_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 OBTENER EMISIÓN CO₂ DE UN USUARIO ESPECÍFICO (ADMIN)
    """
    try:
        user_id = get_current_user(token)
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        if not admin or admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Solo administradores pueden ver emisiones de otros usuarios")

        usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
        if not usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        co2 = db.query(CO2).filter(CO2.id_usuario == usuario_id).first()
        if not co2:
            raise HTTPException(status_code=404, detail="No hay datos de emisión CO₂ para este usuario")

        return {
            "success": True,
            "data": {
                "id": co2.id,
                "id_usuario": co2.id_usuario,
                "usuario_nombre": usuario.nombre,
                "usuario_correo": usuario.correo,
                "calculo_emision_co2": co2.calculo_emision_co2,
                "creado_en": co2.creado_en,
                "actualizado_en": co2.actualizado_en,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener emisión CO₂")


from fastapi import Query, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.co2 import CO2
from app.config.connection import get_db
from app.routes.co2 import get_current_user  # asegúrate de importar correctamente






