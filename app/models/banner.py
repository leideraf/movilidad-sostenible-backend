from sqlalchemy import Column, Integer, String, Date
from app.config.connection import Base
from datetime import date

class Banner(Base):
    __tablename__ = "banners"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(120), nullable=False)
    imagen_url = Column(String(255), nullable=False)
    fecha_publicacion = Column(Date, default=date.today)
