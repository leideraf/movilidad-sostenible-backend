from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.connection import get_db
from app.models.usuarios import Usuario, EstadoEnum, RolEnum
from app.services.adminService import (
    autenticar_admin,
    create_access_token,
    decode_token,
    crear_admin_demo,
    hash_password,
)
from app.schemas.usuarios import UsuarioLogin, UsuarioResponse, AuthResponse
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/admin", tags=["Administración"])

# ============================================
# SCHEMAS
# ============================================
class AdminCreate(BaseModel):
    """Schema para crear un nuevo administrador"""
    nombre: str
    correo: EmailStr
    contrasena: str

# ============================================
# HELPER: Verificar que sea admin
# ============================================
def verify_admin(token: str):
    """Verifica que el token sea de admin"""
    print(f"🔍 Token recibido: {token[:20] if token else 'None'}...")
    
    if not token:
        raise HTTPException(status_code=401, detail="Token no proporcionado")
    
    try:
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = decode_token(token)
        
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        user_id = payload.get("sub")
        return payload
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error en verify_admin: {type(e).__name__}: {e}")
        raise HTTPException(status_code=401, detail=f"Token inválido: {str(e)}")

# ============================================
# POST: Login admin
# ============================================
@router.post("/login", response_model=AuthResponse)
def login_admin(credenciales: UsuarioLogin, db: Session = Depends(get_db)):
    """
    🔑 Login de administrador
    
    Demo:
    - correo: admin@movilidad.com
    - contraseña: admin123
    """
    crear_admin_demo(db)
    
    usuario = autenticar_admin(db, credenciales.correo, credenciales.contrasena)
    
    if usuario is None:
        raise HTTPException(status_code=401, detail="Credenciales inválidas o no es administrador")
    
    access_token = create_access_token(data={"sub": usuario.id})
    
    return AuthResponse(
        user=UsuarioResponse.model_validate(usuario),
        access_token=access_token,
        token_type="bearer"
    )

# ============================================
# POST: Crear nuevo administrador
# ============================================
@router.post("/crear-admin")
def crear_nuevo_admin(
    admin_data: AdminCreate,
    token: str = Query(None, description="JWT token (solo requerido si ya hay admins)"),
    db: Session = Depends(get_db)
):
    """
    👨‍💼 Crear un nuevo administrador
    
    IMPORTANTE:
    - El PRIMER admin NO necesita token
    - Los siguientes admins SÍ necesitan token de admin existente
    
    Body:
    {
        "nombre": "Nuevo Admin",
        "correo": "newadmin@movilidad.com",
        "contrasena": "AdminPassword123"
    }
    """
    try:
        # ✅ Contar cuántos admins ya existen
        admin_count = db.query(Usuario).filter(Usuario.rol == RolEnum.ADMINISTRADOR).count()
        print(f"📊 Admins existentes: {admin_count}")
        
        # ✅ Si ya hay admins, verificar token
        if admin_count > 0:
            if not token:
                raise HTTPException(status_code=401, detail="Se requiere token para crear más admins")
            
            payload = verify_admin(token)
            
            # Verificar que quien crea es administrador
            user_id = int(payload.get("sub"))
            admin_actual = db.query(Usuario).filter(Usuario.id == user_id).first()
            
            if not admin_actual:
                raise HTTPException(status_code=401, detail="Admin no encontrado")
            
            if admin_actual.rol != RolEnum.ADMINISTRADOR:
                raise HTTPException(status_code=403, detail="Acceso denegado - No eres administrador")
        
        # ✅ Verificar que el correo no exista
        correo_existe = db.query(Usuario).filter(Usuario.correo == admin_data.correo).first()
        if correo_existe:
            raise HTTPException(status_code=400, detail="El correo ya está registrado")
        
        # ✅ Validar contraseña
        if len(admin_data.contrasena) < 6:
            raise HTTPException(status_code=400, detail="La contraseña debe tener mínimo 6 caracteres")
        
        # ✅ Crear nuevo administrador
        hashed_password = hash_password(admin_data.contrasena)
        
        nuevo_admin = Usuario(
            nombre=admin_data.nombre,
            correo=admin_data.correo,
            contrasena=hashed_password,
            rol=RolEnum.ADMINISTRADOR,
            estado=EstadoEnum.ACTIVO
        )
        
        db.add(nuevo_admin)
        db.commit()
        db.refresh(nuevo_admin)
        
        print(f"✅ Nuevo administrador creado: {nuevo_admin.nombre}")
        
        # Crear token para el nuevo admin
        access_token = create_access_token(data={"sub": nuevo_admin.id})
        
        return {
            "success": True,
            "message": "Administrador creado correctamente",
            "data": {
                "id": nuevo_admin.id,
                "nombre": nuevo_admin.nombre,
                "correo": nuevo_admin.correo,
                "rol": nuevo_admin.rol.value,
                "estado": nuevo_admin.estado.value,
                "creado_en": nuevo_admin.created_at.isoformat(),
            },
            "access_token": access_token,
            "token_type": "bearer"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error al crear administrador: {e}")
        raise HTTPException(status_code=500, detail="Error al crear administrador")

# ============================================
# GET: Obtener perfil admin
# ============================================
@router.get("/me")
def get_admin_me(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    👤 Obtener información del administrador autenticado
    
    Parámetro: token (JWT)
    """
    payload = verify_admin(token)
    
    try:
        user_id = int(payload.get("sub"))
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            raise HTTPException(status_code=401, detail="Admin no encontrado")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="No tienes permisos de administrador")
        
        return {
            "success": True,
            "data": {
                "id": admin.id,
                "nombre": admin.nombre,
                "correo": admin.correo,
                "rol": admin.rol,
                "estado": admin.estado,
                "creado_en": admin.created_at,
                "actualizado_en": admin.updated_at,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener perfil")

# ============================================
# GET: Listar todos los colaboradores
# ============================================
@router.get("/usuarios/listar")
def listar_usuarios_admin(
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    📋 Listar todos los colaboradores (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    payload = verify_admin(token)
    
    try:
        user_id = int(payload.get("sub"))
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            raise HTTPException(status_code=401, detail="Admin no encontrado")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Acceso denegado - No eres administrador")
        
        usuarios = db.query(Usuario).filter(Usuario.rol != RolEnum.ADMINISTRADOR).all()
        
        return {
            "success": True,
            "total": len(usuarios),
            "data": [
                {
                    "id": u.id,
                    "nombre": u.nombre,
                    "correo": u.correo,
                    "rol": u.rol,
                    "estado": u.estado,
                    "creado_en": u.created_at,
                    "actualizado_en": u.updated_at,
                }
                for u in usuarios
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al listar usuarios")

# ============================================
# PUT: Inactivar usuario
# ============================================
@router.put("/usuarios/inactivar/{usuario_id}")
def inactivar_usuario(
    usuario_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ❌ Inactivar un colaborador (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    payload = verify_admin(token)
    
    try:
        user_id = int(payload.get("sub"))
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            raise HTTPException(status_code=401, detail="Admin no encontrado")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Acceso denegado - No eres administrador")
        
        usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
        
        if not usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        if usuario.rol == RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="No puedes inactivar a otro administrador")
        
        usuario.estado = EstadoEnum.INACTIVO
        db.commit()
        db.refresh(usuario)
        
        return {
            "success": True,
            "message": f"Usuario {usuario.nombre} inactivado correctamente",
            "data": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "correo": usuario.correo,
                "estado": usuario.estado,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al inactivar usuario")

# ============================================
# PUT: Activar usuario
# ============================================
@router.put("/usuarios/activar/{usuario_id}")
def activar_usuario(
    usuario_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    ✅ Activar un colaborador (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    payload = verify_admin(token)
    
    try:
        user_id = int(payload.get("sub"))
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            raise HTTPException(status_code=401, detail="Admin no encontrado")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Acceso denegado - No eres administrador")
        
        usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
        
        if not usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        usuario.estado = EstadoEnum.ACTIVO
        db.commit()
        db.refresh(usuario)
        
        return {
            "success": True,
            "message": f"Usuario {usuario.nombre} activado correctamente",
            "data": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "correo": usuario.correo,
                "estado": usuario.estado,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al activar usuario")

# ============================================
# GET: Obtener información de un usuario
# ============================================
@router.get("/usuarios/{usuario_id}")
def obtener_usuario(
    usuario_id: int,
    token: str = Query(..., description="JWT token"),
    db: Session = Depends(get_db)
):
    """
    🔍 Obtener información de un colaborador (ADMIN ONLY)
    
    Parámetro: token (JWT)
    """
    payload = verify_admin(token)
    
    try:
        user_id = int(payload.get("sub"))
        admin = db.query(Usuario).filter(Usuario.id == user_id).first()
        
        if not admin:
            raise HTTPException(status_code=401, detail="Admin no encontrado")
        
        if admin.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="Acceso denegado - No eres administrador")
        
        usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
        
        if not usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        return {
            "success": True,
            "data": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "correo": usuario.correo,
                "rol": usuario.rol,
                "estado": usuario.estado,
                "creado_en": usuario.created_at,
                "actualizado_en": usuario.updated_at,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener usuario")