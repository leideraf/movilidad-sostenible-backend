from sqlalchemy import Column, Integer, ForeignKey, Float, Date, DateTime
from app.config.connection import Base
from datetime import datetime, date

class CO2(Base):
    """Modelo para consolidado de emisión o ahorro de CO₂ por usuario"""
    __tablename__ = "co2"

    id = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    calculo_emision_co2 = Column(Float, nullable=False)  # Emisión o ahorro
    fecha = Column(Date, default=date.today, nullable=False)  # ✅ NUEVO campo de fecha
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return (
            f"<CO2(id={self.id}, id_usuario={self.id_usuario}, "
            f"calculo_emision_co2={self.calculo_emision_co2}, fecha={self.fecha})>"
        )
