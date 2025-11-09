from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Date, Time
from app.config.connection import Base
from datetime import datetime, date

class Ruta(Base):
    """Modelo para registrar las rutas de los usuarios"""
    __tablename__ = "rutas"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    
    fecha = Column(Date, nullable=False)        # ✅ CAMBIADO A Date
    hora = Column(String(5), nullable=False)    # Formato: HH:MM
    transporte = Column(Integer, nullable=False)  # ID del tipo de transporte
    tiempo = Column(Integer, nullable=False)    # En minutos
    distancia = Column(Float, nullable=False)   # En kilómetros
    
    # Timestamps
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Ruta(id={self.id}, usuario_id={self.usuario_id}, fecha={self.fecha}, transporte={self.transporte})>"