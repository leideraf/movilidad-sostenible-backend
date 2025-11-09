from sqlalchemy import Column, Integer, String, Enum, DateTime, Text
from app.config.connection import Base
from datetime import datetime
import enum

class RolEnum(str, enum.Enum):
    """Enum para los roles de usuarios"""
    ADMINISTRADOR = "administrador"
    COLABORADOR = "colaborador"

class EstadoEnum(str, enum.Enum):
    """Enum para el estado del usuario"""
    ACTIVO = "activo"
    INACTIVO = "inactivo"

class Usuario(Base):
    """Modelo de Usuario para la tabla usuarios"""
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(255), nullable=False)
    correo = Column(String(255), unique=True, nullable=False, index=True)
    contrasena = Column(String(255), nullable=False)
    rol = Column(Enum(RolEnum), default=RolEnum.COLABORADOR, nullable=False)
    estado = Column(Enum(EstadoEnum), default=EstadoEnum.ACTIVO, nullable=False)
    foto_perfil = Column(Text, nullable=True)  # URL o base64
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Usuario(id={self.id}, nombre={self.nombre}, correo={self.correo}, rol={self.rol}, estado={self.estado})>"