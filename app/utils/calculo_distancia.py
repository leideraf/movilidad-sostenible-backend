"""
Módulo para calcular la distancia casa-trabajo basado en el tiempo promedio
y una velocidad promedio estimada.

Fórmula: Distancia = Velocidad × Tiempo
"""

def calcular_distancia_casa_trabajo(tiempo_promedio_minutos: float, velocidad_promedio_kmh: float = 15) -> float:
    """
    Calcula la distancia casa-trabajo en kilómetros.
    
    Args:
        tiempo_promedio_minutos: Tiempo promedio de viaje en minutos
        velocidad_promedio_kmh: Velocidad promedio en km/h (por defecto 15 km/h)
    
    Returns:
        float: Distancia en kilómetros
    
    Ejemplo:
        calcular_distancia_casa_trabajo(30, 15) = 7.5 km
        (30 minutos / 60 = 0.5 horas × 15 km/h = 7.5 km)
    """
    # Convertir minutos a horas
    tiempo_horas = tiempo_promedio_minutos / 60
    
    # Aplicar fórmula: Distancia = Velocidad × Tiempo
    distancia = velocidad_promedio_kmh * tiempo_horas
    
    return round(distancia, 2)

def calcular_distancia_con_velocidad_transporte(
    tiempo_promedio_minutos: float, 
    velocidad_transporte_kmh: float
) -> float:
    """
    Calcula la distancia usando la velocidad específica del tipo de transporte.
    
    Args:
        tiempo_promedio_minutos: Tiempo promedio de viaje en minutos
        velocidad_transporte_kmh: Velocidad del transporte específico en km/h
    
    Returns:
        float: Distancia en kilómetros
    """
    return calcular_distancia_casa_trabajo(tiempo_promedio_minutos, velocidad_transporte_kmh)