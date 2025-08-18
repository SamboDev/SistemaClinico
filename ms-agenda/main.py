import os, uuid
from datetime import datetime, timedelta, date, time
from fastapi import FastAPI, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base

PORT = int(os.getenv("PORT", "3001"))
DB_PATH = os.getenv("DB_PATH", "/data/ms_agenda.db")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:3000").split(",")]
DATABASE_URL = f"sqlite:////{DB_PATH.lstrip('/')}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class Slot(Base):
    __tablename__ = "slot"
    id = Column(String, primary_key=True)
    medico_id = Column(String, index=True, nullable=False)
    inicio = Column(DateTime, index=True, nullable=False)
    fin = Column(DateTime, nullable=False)
    reservado = Column(Boolean, nullable=False, default=False)
    __table_args__ = (UniqueConstraint("medico_id","inicio",name="uq_medico_inicio"),)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ms-agenda")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def seed():
    db = Session()
    try:
        today = date.today()
        if not db.query(Slot).first():
            # Slots para med-1 cada 30 min de 09:00 a 11:30 hoy
            start = datetime.combine(today, time(hour=9, minute=0))
            for i in range(6):
                ini = start + timedelta(minutes=30*i)
                fin = ini + timedelta(minutes=30)
                db.add(Slot(id=str(uuid.uuid4()), medico_id="med-1", inicio=ini, fin=fin, reservado=False))
            db.commit()
    finally:
        db.close()

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/agenda/slots")
def slots(medicoId: str = Query(...), fecha: date = Query(...)):
    db = Session()
    try:
        day_start = datetime(fecha.year, fecha.month, fecha.day)
        day_end = day_start + timedelta(days=1)
        q = db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio>=day_start, Slot.inicio<day_end).order_by(Slot.inicio)
        return [{"id":s.id,"medicoId":s.medico_id,"inicio":s.inicio.isoformat(),"fin":s.fin.isoformat(),"reservado":s.reservado} for s in q.all()]
    finally:
        db.close()

@app.post("/api/agenda/ocupar")
def ocupar(payload: dict = Body(...)):
    medicoId = payload["medicoId"]; inicio = datetime.fromisoformat(payload["inicio"])
    db = Session()
    try:
        s = db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio==inicio, Slot.reservado==False).first()
        if not s: return {"error":"400_SLOT_OCUPADO_O_INEXISTENTE"}
        s.reservado = True; db.commit()
        return {"ok": True}
    finally:
        db.close()

@app.post("/api/agenda/liberar")
def liberar(payload: dict = Body(...)):
    medicoId = payload["medicoId"]; inicio = datetime.fromisoformat(payload["inicio"])
    db = Session()
    try:
        s = db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio==inicio).first()
        if not s: return {"error":"404_SLOT_INEXISTENTE"}
        s.reservado = False; db.commit()
        return {"ok": True}
    finally:
        db.close()
