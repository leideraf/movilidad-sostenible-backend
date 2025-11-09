import cloudinary
import cloudinary.uploader
import cloudinary.api
import os

# Configura tus credenciales (guárdalas en variables de entorno)
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET")
)
