from sqlalchemy.orm import Session
from app.models.rutas import Ruta
from app.models.tipo_transporte import TipoTransporte
from app.models.respuestas_co2 import RespuestasCO2
from app.models.co2 import CO2
from app.utils.calculo_emision_co2 import calcular_promedios  # ya existe

def calcular_y_guardar_ahorro_desde_ruta(usuario_id: int, ruta_id: int, db: Session):
    """
    Recalcula la base (por_ruta, diaria, semanal, mensual) con calcular_promedios,
    calcula la emisión de la ruta finalizada y obtiene los ahorros por tarjeta.
    Guarda en CO2.calculo_emision_co2 el AHORRO POR RUTA.
    """
    # 1) Ruta + transporte
    ruta = db.query(Ruta).filter(Ruta.id == ruta_id, Ruta.usuario_id == usuario_id).first()
    if not ruta:
        return {"success": False, "message": "Ruta no encontrada"}

    transporte = db.query(TipoTransporte).filter(TipoTransporte.id == ruta.transporte).first()
    if not transporte:
        return {"success": False, "message": "Tipo de transporte no encontrado"}

    emision_por_km = transporte.emision_co2 or 0.0
    emision_ruta = round((ruta.distancia or 0.0) * emision_por_km, 4)

    # 2) Recalcular base con respuestas del usuario
    respuestas = db.query(RespuestasCO2).filter(RespuestasCO2.usuario_id == usuario_id).all()
    transportes = db.query(TipoTransporte).all()
    transportes_dict = {t.id: (t.emision_co2 or 0.0) for t in transportes}

    base = calcular_promedios(respuestas, transportes_dict)  # {"detalle": [...], "promedio": {...}}
    promedio = base.get("promedio", {})
    base_ruta    = float(promedio.get("por_ruta", 0.0))   # lo añadiste recientemente
    base_diaria  = float(promedio.get("diaria", 0.0))
    base_semanal = float(promedio.get("semanal", 0.0))
    base_mensual = float(promedio.get("mensual", 0.0))

    # 3) Ahorros: restamos ESTA ruta a cada tarjeta
    ahorro_ruta    = max(0.0, round(base_ruta    - emision_ruta, 4))
    ahorro_diaria  = max(0.0, round(base_diaria  - emision_ruta, 4))
    ahorro_semanal = max(0.0, round(base_semanal - emision_ruta, 4))
    ahorro_mensual = max(0.0, round(base_mensual - emision_ruta, 4))

    # 4) Guardar AHORRO POR RUTA en tabla CO2 (una sola columna float disponible)
    co2_row = db.query(CO2).filter(CO2.id_usuario == usuario_id).first()
    if co2_row:
        co2_row.calculo_emision_co2 = ahorro_ruta
    else:
        co2_row = CO2(id_usuario=usuario_id, calculo_emision_co2=ahorro_ruta)
        db.add(co2_row)
    db.commit()
    db.refresh(co2_row)

    return {
        "success": True,
        "message": "Ahorro calculado (por ruta) y registrado correctamente",
        "data": {
            "usuario_id": usuario_id,
            "ruta_id": ruta_id,
            "distancia_km": ruta.distancia,
            "transporte": transporte.tipo_transporte,
            "emision_transporte_kg_km": emision_por_km,
            "emision_ruta_kg": emision_ruta,
            "base": {
                "por_ruta": base_ruta,
                "diaria": base_diaria,
                "semanal": base_semanal,
                "mensual": base_mensual
            },
            "ahorro": {
                "por_ruta": ahorro_ruta,
                "diaria": ahorro_diaria,
                "semanal": ahorro_semanal,
                "mensual": ahorro_mensual
            },
            "co2_guardado": co2_row.calculo_emision_co2  # ahora es el ahorro POR RUTA
        }
    }

