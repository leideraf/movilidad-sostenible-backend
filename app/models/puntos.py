from sqlalchemy import Column, Integer, ForeignKey, Date, DateTime
from app.config.connection import Base
from datetime import datetime, date


class Puntos(Base):
    """Modelo para almacenar los puntos obtenidos por cada ruta"""
    __tablename__ = "puntos"

    id = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    id_ruta = Column(Integer, ForeignKey("rutas.id"), nullable=False, index=True)
    cantidad_puntos = Column(Integer, nullable=False)  # ✅ nuevo campo
    fecha = Column(Date, default=date.today, nullable=False)

    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return (
            f"<Puntos(id={self.id}, usuario={self.id_usuario}, ruta={self.id_ruta}, "
            f"cantidad_puntos={self.cantidad_puntos}, fecha={self.fecha})>"
        )

