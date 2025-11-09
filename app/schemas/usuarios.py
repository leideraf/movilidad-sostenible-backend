from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class UsuarioBase(BaseModel):
    """Schema base con campos comunes"""
    nombre: str = Field(..., min_length=3, max_length=255, description="Nombre del usuario")
    correo: EmailStr = Field(..., description="Email único del usuario")

class UsuarioRegister(UsuarioBase):
    """Schema para el registro de usuarios"""
    contrasena: str = Field(..., min_length=6, description="Contraseña mínimo 6 caracteres")

class UsuarioLogin(BaseModel):
    """Schema para login"""
    correo: EmailStr = Field(..., description="Email del usuario")
    contrasena: str = Field(..., description="Contraseña del usuario")

class UsuarioResponse(UsuarioBase):
    """Schema para respuesta de usuario (sin contraseña)"""
    id: int
    rol: str
    estado: str
    foto_perfil: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class AuthResponse(BaseModel):
    """Schema para respuesta de autenticación"""
    user: UsuarioResponse
    access_token: str
    token_type: str = "bearer"

class UsuarioUpdate(BaseModel):
    """Schema para actualizar usuario (solo ciertos campos)"""
    nombre: Optional[str] = Field(None, min_length=3, max_length=255)
    foto_perfil: Optional[str] = None

    class Config:
        from_attributes = True