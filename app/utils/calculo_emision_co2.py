"""
Utilidad para calcular emisiones de CO₂ basadas en los cuestionarios del usuario.
"""

def calcular_emision_por_cuestionario(respuesta, emision_por_km: float):
    """
    Calcula la emisión diaria, semanal, mensual y por ruta de CO₂ para un cuestionario.
    
    Fórmulas:
    - diaria = distancia × viajes_por_dia × emision_por_km
    - semanal = diaria × uso_veces_por_semana
    - mensual = semanal × 4  (aprox. 4 semanas)
    - por_ruta = diaria / viajes_por_dia
    """
    if not all([
        respuesta.distancia_casa_trabajo,
        respuesta.viajes_por_dia,
        respuesta.uso_veces_por_semana,
        emision_por_km
    ]):
        return {"diaria": 0, "semanal": 0, "mensual": 0, "por_ruta": 0}

    diaria = respuesta.distancia_casa_trabajo * respuesta.viajes_por_dia * emision_por_km
    semanal = diaria * respuesta.uso_veces_por_semana
    mensual = semanal * 4
    por_ruta = diaria / respuesta.viajes_por_dia if respuesta.viajes_por_dia else 0

    return {
        "diaria": round(diaria, 2),
        "semanal": round(semanal, 2),
        "mensual": round(mensual, 2),
        "por_ruta": round(por_ruta, 2),
    }


def calcular_promedios(respuestas, transportes_dict):
    """
    Calcula los promedios globales de emisión (día, semana, mes, ruta)
    entre todos los cuestionarios de un usuario.
    """
    total_dia = total_semana = total_mes = total_ruta = 0
    total_cuestionarios = len(respuestas)
    resultados = []

    for r in respuestas:
        emision_km = transportes_dict.get(r.tipo_transporte, 0)
        valores = calcular_emision_por_cuestionario(r, emision_km)
        resultados.append({
            "id": r.id,
            "tipo_transporte": r.tipo_transporte,
            "uso_veces_por_semana": r.uso_veces_por_semana,
            "viajes_por_dia": r.viajes_por_dia,
            "tiempo_promedio_casa_trabajo": r.tiempo_promedio_casa_trabajo,
            "distancia_casa_trabajo": r.distancia_casa_trabajo,
            "emision_diaria": valores["diaria"],
            "emision_semanal": valores["semanal"],
            "emision_mensual": valores["mensual"],
            "emision_por_ruta": valores["por_ruta"],
        })
        total_dia += valores["diaria"]
        total_semana += valores["semanal"]
        total_mes += valores["mensual"]
        total_ruta += valores["por_ruta"]

    if total_cuestionarios == 0:
        return {
            "detalle": [],
            "promedio": {"diaria": 0, "semanal": 0, "mensual": 0, "por_ruta": 0}
        }

    return {
        "detalle": resultados,
        "promedio": {
            "diaria": round(total_dia / total_cuestionarios, 2),
            "semanal": round(total_semana / total_cuestionarios, 2),
            "mensual": round(total_mes / total_cuestionarios, 2),
            "por_ruta": round(total_ruta / total_cuestionarios, 2),
        },
    }


