from sqlalchemy import Column, Integer, ForeignKey, DateTime, Float
from app.config.connection import Base
from datetime import datetime

class RespuestasCO2(Base):
    """Modelo para respuestas del cuestionario de CO2"""
    __tablename__ = "respuestas_co2"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    id_pregunta = Column(Integer, ForeignKey("formulario.id"), nullable=False, index=True)
    tipo_transporte = Column(Integer, ForeignKey("tipo_transporte.id"), nullable=False, index=True)
    uso_veces_por_semana = Column(Integer, nullable=False)  # Cuántas veces usa este transporte por semana
    viajes_por_dia = Column(Integer, nullable=True)  # Viajes promedio por día
    tiempo_promedio_casa_trabajo = Column(Float, nullable=False)  # Tiempo en minutos
    distancia_casa_trabajo = Column(Float, nullable=True)  # Distancia en km (calculada automáticamente)
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<RespuestasCO2(id={self.id}, usuario_id={self.usuario_id}, id_pregunta={self.id_pregunta})>"