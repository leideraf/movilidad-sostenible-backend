from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.models.usuarios import Usuario, EstadoEnum, RolEnum
import os
from dotenv import load_dotenv
from passlib.context import CryptContext
from jose import jwt, JWTError

load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = os.getenv("SECRET_KEY", "movilidad_sostenible_dev_key_2025")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

def hash_password(password: str) -> str:
    password_truncated = password[:72]
    return pwd_context.hash(password_truncated)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_truncated = plain_password[:72]
    return pwd_context.verify(password_truncated, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crear token JWT con sub como string"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # ✅ IMPORTANTE: Convertir sub a string ANTES de codificar
    if "sub" in to_encode:
        to_encode["sub"] = str(to_encode["sub"])
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """Decodificar y validar un token JWT"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
        
    except JWTError as e:
        print(f"❌ Error JWT: {type(e).__name__}: {e}")
        return None
    except Exception as e:
        print(f"❌ Error general: {type(e).__name__}: {e}")
        return None

def obtener_usuario_por_correo(db: Session, correo: str) -> Optional[Usuario]:
    """Obtener usuario por correo"""
    return db.query(Usuario).filter(Usuario.correo == correo).first()

def obtener_usuario_por_id(db: Session, usuario_id: int) -> Optional[Usuario]:
    """Obtener usuario por ID"""
    return db.query(Usuario).filter(Usuario.id == usuario_id).first()

def usuario_existe(db: Session, correo: str) -> bool:
    """Verificar si un usuario ya existe"""
    return db.query(Usuario).filter(Usuario.correo == correo).first() is not None

def autenticar_usuario(db: Session, correo: str, contrasena: str) -> Optional[Usuario]:
    """Autenticar usuario (colaborador)"""
    usuario = obtener_usuario_por_correo(db, correo)
    
    if not usuario:
        return None
    
    if not verify_password(contrasena, usuario.contrasena):
        return None
    
    if usuario.estado != EstadoEnum.ACTIVO:
        return None
    
    return usuario

def crear_usuario(db: Session, correo: str, nombre: str, contrasena: str) -> Usuario:
    """Crear nuevo usuario (colaborador)"""
    hashed_password = hash_password(contrasena)
    
    nuevo_usuario = Usuario(
        nombre=nombre,
        correo=correo,
        contrasena=hashed_password,
        rol=RolEnum.COLABORADOR,
        estado=EstadoEnum.ACTIVO
    )
    
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    
    return nuevo_usuario