# main.py — Conexión base de datos FastAPI + PostgreSQL
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config.connection import engine, Base
from sqlalchemy import text

# Importar rutas
from app.routes.auth import router as auth_router
from app.routes.admin import router as admin_router
from app.routes.rutas import router as rutas_router
from app.routes.adminTransporteSostenible import router as admin_transporte_router
from app.routes.formulario import router as formulario_router
from app.routes.tipo_transporte import router as tipo_transporte_router
from app.routes.respuestas_co2 import router as respuestas_co2_router
from app.routes.co2 import router as co2_router
from app.routes import transporte_public
from app.routes.puntos import router as puntos_router
from app.routes.banner_router import router as banner_router



# 🚀 Inicializar FastAPI
app = FastAPI(
    title="API Movilidad Sostenible 2025 🚲🌿",
    description="Backend conexión con PostgreSQL",
    version="1.0.0",
)

# 🌐 Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://10.0.2.2:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*", "Authorization"],
)

# ⚙️ Verificar conexión a la base de datos al iniciar
@app.on_event("startup")
def startup_event():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            print("✅ Conexión a base de datos exitosa 🚀")
            Base.metadata.create_all(bind=engine)
            print("✅ Tablas creadas/verificadas 🚀")
    except Exception as e:
        print("❌ Error al conectar con la base de datos:", e)

# 🏠 Ruta raíz
@app.get("/")
def root():
    return {
        "ok": True,
        "message": "🚲 API Movilidad Sostenible 2025 conectada correctamente 🚀",
        "docs": "http://127.0.0.1:8000/docs",
        "health": "http://127.0.0.1:8000/health",
    }

# 🏥 Endpoint de salud
@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Conexión establecida con la base de datos 🚀"}

# 📡 Incluir rutas
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(rutas_router)
app.include_router(admin_transporte_router)
app.include_router(formulario_router)
app.include_router(tipo_transporte_router)
app.include_router(respuestas_co2_router)
app.include_router(co2_router)
app.include_router(transporte_public.router)
app.include_router(puntos_router)
app.include_router(banner_router)



# ❌ Manejo global de errores
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    print(f"❌ Error global: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor", "error": str(exc)},
    )

# ▶️ Ejecución directa del servidor
if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Iniciando servidor en http://127.0.0.1:8000")
    print("📚 Documentación interactiva: http://127.0.0.1:8000/docs")
    print("💓 Endpoint de estado: http://127.0.0.1:8000/health\n")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)




