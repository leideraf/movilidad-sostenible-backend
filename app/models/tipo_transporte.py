from sqlalchemy import Column, Integer, String, Enum, Float, DateTime
from app.config.connection import Base
from datetime import datetime
import enum

class TipoCombustibleEnum(str, enum.Enum):
    """Tipos de combustible"""
    GASOLINA = "gasolina"
    DIESEL = "diesel"
    ELECTRICO = "electrico"
    HIBRIDO = "hibrido"
    NO_APLICA = "no_aplica"

class TipoTransporte(Base):
    """Modelo para tipos de transporte"""
    __tablename__ = "tipo_transporte"

    id = Column(Integer, primary_key=True, index=True)
    tipo_transporte = Column(String(100), nullable=False, index=True)
    tipo_combustible = Column(Enum(TipoCombustibleEnum), default=TipoCombustibleEnum.NO_APLICA, nullable=False)
    emision_co2 = Column(Float, nullable=True)  # kg de CO2 por km
    velocidad_promedio = Column(Float, nullable=True)  # km/h
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<TipoTransporte(id={self.id}, tipo_transporte={self.tipo_transporte}, combustible={self.tipo_combustible})>"