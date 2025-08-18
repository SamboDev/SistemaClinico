import os, uuid
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base

PORT = int(os.getenv("PORT", "3000"))
DB_PATH = os.getenv("DB_PATH", "/data/ms_catalogos.db")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")]

DATABASE_URL = f"sqlite:////{DB_PATH.lstrip('/')}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class Especialidad(Base):
    __tablename__ = "especialidad"
    id = Column(String, primary_key=True)
    nombre = Column(String, unique=True, nullable=False)
    descripcion = Column(Text, nullable=True)

class Consultorio(Base):
    __tablename__ = "consultorio"
    id = Column(String, primary_key=True)
    codigo = Column(String, unique=True, nullable=False)
    descripcion = Column(Text, nullable=True)

class Medico(Base):
    __tablename__ = "medico"
    id = Column(String, primary_key=True)
    nombre = Column(String, nullable=False, index=True)
    especialidad_id = Column(String, ForeignKey("especialidad.id"), nullable=False, index=True)
    consultorio_id = Column(String, ForeignKey("consultorio.id"), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    __table_args__ = (UniqueConstraint("nombre","especialidad_id", name="uq_medico_nombre_especialidad"),)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ms-catalogos")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def seed():
    db = Session()
    try:
        if not db.query(Especialidad).first():
            esp1 = Especialidad(id=str(uuid.uuid4()), nombre="Medicina General")
            esp2 = Especialidad(id=str(uuid.uuid4()), nombre="Pediatría")
            esp3 = Especialidad(id=str(uuid.uuid4()), nombre="Cardiología")
            c1 = Consultorio(id=str(uuid.uuid4()), codigo="C-101", descripcion="Planta baja")
            c2 = Consultorio(id=str(uuid.uuid4()), codigo="C-202", descripcion="Segundo piso")
            db.add_all([esp1, esp2, esp3, c1, c2])
            db.commit()
            m1 = Medico(id="med-1", nombre="Dra. Gómez", especialidad_id=esp1.id, consultorio_id=c1.id, activo=True)
            m2 = Medico(id="med-2", nombre="Dr. Pérez",  especialidad_id=esp3.id, consultorio_id=c2.id, activo=True)
            db.add_all([m1,m2]); db.commit()
    finally:
        db.close()

@app.get("/api/health") 
def health(): return {"ok": True}

@app.get("/api/catalogos/especialidades")
def especialidades(q: str | None = Query(default=None)):
    db = Session()
    try:
        qset = db.query(Especialidad)
        if q: qset = qset.filter(Especialidad.nombre.ilike(f"%{q}%"))
        return [{"id":e.id,"nombre":e.nombre,"descripcion":e.descripcion} for e in qset.order_by(Especialidad.nombre).all()]
    finally:
        db.close()

@app.get("/api/catalogos/consultorios")
def consultorios():
    db = Session()
    try:
        qset = db.query(Consultorio).order_by(Consultorio.codigo)
        return [{"id":c.id,"codigo":c.codigo,"descripcion":c.descripcion} for c in qset.all()]
    finally:
        db.close()

@app.get("/api/catalogos/medicos")
def medicos(especialidadId: str | None = None, activo: bool | None = None):
    db = Session()
    try:
        qset = db.query(Medico)
        if especialidadId: qset = qset.filter(Medico.especialidad_id==especialidadId)
        if activo is not None: qset = qset.filter(Medico.activo==activo)
        return [{"id":m.id,"nombre":m.nombre,"especialidadId":m.especialidad_id,"consultorioId":m.consultorio_id,"activo":m.activo} for m in qset.order_by(Medico.nombre).all()]
    finally:
        db.close()
