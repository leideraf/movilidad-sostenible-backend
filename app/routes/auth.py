from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.schemas.usuarios import (
    UsuarioRegister,
    UsuarioLogin,
    UsuarioResponse,
    AuthResponse
)
from app.services.authService import (
    usuario_existe,
    crear_usuario,
    autenticar_usuario,
    create_access_token,
    decode_token,
    obtener_usuario_por_id
)
from app.models.usuarios import Usuario

router = APIRouter(prefix="/auth", tags=["Autenticación"])

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)) -> Usuario:
    if not authorization:
        raise HTTPException(status_code=401, detail="No autorizado")
    
    token = authorization.replace("Bearer ", "")
    payload = decode_token(token)
    
    if payload is None:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    user_id = payload.get("sub")
    usuario = obtener_usuario_por_id(db, user_id)
    
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    
    return usuario

@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(usuario_data: UsuarioRegister, db: Session = Depends(get_db)):
    if usuario_existe(db, usuario_data.correo):
        raise HTTPException(status_code=400, detail="El correo ya está registrado")
    
    nuevo_usuario = crear_usuario(
        db,
        nombre=usuario_data.nombre,
        correo=usuario_data.correo,
        contrasena=usuario_data.contrasena
    )
    
    access_token = create_access_token(data={"sub": nuevo_usuario.id})
    
    return AuthResponse(
        user=UsuarioResponse.model_validate(nuevo_usuario),
        access_token=access_token,
        token_type="bearer"
    )

@router.post("/login", response_model=AuthResponse)
async def login(credenciales: UsuarioLogin, db: Session = Depends(get_db)):
    usuario = autenticar_usuario(db, credenciales.correo, credenciales.contrasena)
    
    if usuario is None:
        raise HTTPException(status_code=401, detail="Credenciales inválidas o usuario inactivo")
    
    access_token = create_access_token(data={"sub": usuario.id})
    
    return AuthResponse(
        user=UsuarioResponse.model_validate(usuario),
        access_token=access_token,
        token_type="bearer"
    )

@router.get("/me", response_model=UsuarioResponse)
async def get_me(usuario: Usuario = Depends(get_current_user)):
    return UsuarioResponse.model_validate(usuario)