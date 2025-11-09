from fastapi import APIRouter, UploadFile, Form, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config.cloudinary_config import cloudinary
from app.config.connection import get_db
from app.models.banner import Banner
from app.models.usuarios import Usuario, RolEnum
from app.services.authService import decode_token
import cloudinary.uploader

router = APIRouter(prefix="/banners", tags=["Banners"])

# ============================================================
# 🔐 HELPER: Verificar que sea administrador
# ============================================================
def verify_admin(token: str, db: Session):
    """Verifica que el token pertenezca a un administrador"""
    if not token:
        raise HTTPException(status_code=401, detail="Token no proporcionado")

    try:
        if token.startswith("Bearer "):
            token = token[7:]

        payload = decode_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Token inválido")

        user_id = int(payload.get("sub"))
        usuario = db.query(Usuario).filter(Usuario.id == user_id).first()

        if not usuario or usuario.rol != RolEnum.ADMINISTRADOR:
            raise HTTPException(status_code=403, detail="No tienes permisos de administrador")

        return usuario

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error de verificación: {e}")
        raise HTTPException(status_code=401, detail="Token inválido o expirado")

# ============================================================
# 🖼️ POST: Subir banner (solo admin)
# ============================================================
@router.post("/subir")
async def subir_banner(
    titulo: str = Form(...),
    imagen: UploadFile = None,
    token: str = Query(..., description="JWT token del administrador"),
    db: Session = Depends(get_db)
):
    """
    🖼️ SUBIR BANNER (Solo administradores)
    Requiere token JWT válido con rol ADMINISTRADOR.
    """
    admin = verify_admin(token, db)

    try:
        upload_result = cloudinary.uploader.upload(imagen.file, folder="banners")

        nuevo_banner = Banner(
            titulo=titulo,
            imagen_url=upload_result["secure_url"]
        )
        db.add(nuevo_banner)
        db.commit()
        db.refresh(nuevo_banner)

        return {
            "success": True,
            "message": f"Banner subido correctamente por {admin.nombre}",
            "data": nuevo_banner
        }

    except Exception as e:
        db.rollback()
        print(f"❌ Error al subir banner: {e}")
        raise HTTPException(status_code=500, detail="Error al subir banner")

# ============================================================
# 📋 GET: Listar todos los banners (público)
# ============================================================
@router.get("/listar")
def listar_banners(db: Session = Depends(get_db)):
    """
    📋 LISTAR TODOS LOS BANNERS
    Acceso público (sin token)
    """
    try:
        banners = db.query(Banner).order_by(Banner.fecha_publicacion.desc()).all()
        return {
            "success": True,
            "total": len(banners),
            "data": [
                {
                    "id": b.id,
                    "titulo": b.titulo,
                    "imagen_url": b.imagen_url,
                    "fecha_publicacion": b.fecha_publicacion
                }
                for b in banners
            ]
        }
    except Exception as e:
        print(f"❌ Error al listar banners: {e}")
        raise HTTPException(status_code=500, detail="Error al listar banners")

# ============================================================
# 🔍 GET: Obtener un banner específico (público)
# ============================================================
@router.get("/{banner_id}")
def obtener_banner(banner_id: int, db: Session = Depends(get_db)):
    """
    🔍 OBTENER UN BANNER ESPECÍFICO
    Acceso público (sin token)
    """
    try:
        banner = db.query(Banner).filter(Banner.id == banner_id).first()
        if not banner:
            raise HTTPException(status_code=404, detail="Banner no encontrado")
        return {"success": True, "data": banner}
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error al obtener banner: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener banner")

# ============================================================
# ✏️ PUT: Actualizar banner (solo admin)
# ============================================================
@router.put("/{banner_id}")
async def actualizar_banner(
    banner_id: int,
    titulo: str = Form(None),
    nueva_imagen: UploadFile = None,
    token: str = Query(..., description="JWT token del administrador"),
    db: Session = Depends(get_db)
):
    """
    ✏️ ACTUALIZAR BANNER (Solo administradores)
    Se puede actualizar solo el título o reemplazar la imagen.
    """
    admin = verify_admin(token, db)

    try:
        banner = db.query(Banner).filter(Banner.id == banner_id).first()
        if not banner:
            raise HTTPException(status_code=404, detail="Banner no encontrado")

        # Actualizar título si lo envía
        if titulo:
            banner.titulo = titulo

        # Actualizar imagen si la envía
        if nueva_imagen:
            upload_result = cloudinary.uploader.upload(nueva_imagen.file, folder="banners")
            banner.imagen_url = upload_result["secure_url"]

        db.commit()
        db.refresh(banner)

        return {
            "success": True,
            "message": f"Banner actualizado correctamente por {admin.nombre}",
            "data": banner
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error al actualizar banner: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar banner")

# ============================================================
# ❌ DELETE: Eliminar banner (solo admin)
# ============================================================
@router.delete("/{banner_id}")
def eliminar_banner(
    banner_id: int,
    token: str = Query(..., description="JWT token del administrador"),
    db: Session = Depends(get_db)
):
    """
    ❌ ELIMINAR BANNER (Solo administradores)
    Elimina el registro de la base de datos (y opcionalmente la imagen de Cloudinary)
    """
    admin = verify_admin(token, db)

    try:
        banner = db.query(Banner).filter(Banner.id == banner_id).first()
        if not banner:
            raise HTTPException(status_code=404, detail="Banner no encontrado")

        # (Opcional) eliminar de Cloudinary
        try:
            public_id = banner.imagen_url.split("/")[-1].split(".")[0]
            cloudinary.uploader.destroy(f"banners/{public_id}")
        except Exception:
            print("⚠️ No se pudo eliminar la imagen de Cloudinary, pero se eliminará el registro.")

        db.delete(banner)
        db.commit()

        return {
            "success": True,
            "message": f"Banner eliminado correctamente por {admin.nombre}"
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error al eliminar banner: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar banner")

