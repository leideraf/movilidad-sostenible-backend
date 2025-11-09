from sqlalchemy import Column, Integer, String, Enum, DateTime, Text
from app.config.connection import Base
from datetime import datetime
import enum

class CategoriaEnum(str, enum.Enum):
    """Categorías de preguntas del formulario"""
    MOVILIDAD = "movilidad"
    SOSTENIBILIDAD = "sostenibilidad"
    GENERAL = "general"

class Formulario(Base):
    """Modelo para preguntas del formulario"""
    __tablename__ = "formulario"

    id = Column(Integer, primary_key=True, index=True)
    pregunta = Column(Text, nullable=False)
    categoria = Column(Enum(CategoriaEnum), default=CategoriaEnum.GENERAL, nullable=False)
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Formulario(id={self.id}, pregunta={self.pregunta[:50]}, categoria={self.categoria})>"