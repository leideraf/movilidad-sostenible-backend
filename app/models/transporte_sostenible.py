from sqlalchemy import Column, Integer, String, Float, DateTime
from app.config.connection import Base
from datetime import datetime

class TransporteSostenible(Base):
    """Modelo para tipos de transporte sostenible con puntos"""
    __tablename__ = "transportesostenible"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False, index=True)
    puntos = Column(Float, default=0.0, nullable=False)  # Puntos asignados al usar este transporte
    emision_co2 = Column(Float, nullable=True)  # kg de CO2 por km
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<TransporteSostenible(id={self.id}, nombre={self.nombre}, puntos={self.puntos}, emision_co2={self.emision_co2})>"