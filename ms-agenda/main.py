import os, uuid
from datetime import datetime, timedelta, date, time
from fastapi import FastAPI, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base
from fastapi import HTTPException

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

@app.post("/api/agenda/slots/generar")
def generar(payload: dict = Body(...)):
    # payload: { medicoId, fechaInicio:"YYYY-MM-DD", fechaFin:"YYYY-MM-DD",
    #            desdeHora:"HH:MM", hastaHora:"HH:MM", cadaMinutos:30,
    #            limpiarPrevio: bool (opcional) }
    try:
        medicoId     = payload["medicoId"]
        f_ini        = date.fromisoformat(payload["fechaInicio"])
        f_fin        = date.fromisoformat(payload["fechaFin"])
        h_desde_h, h_desde_m = map(int, payload["desdeHora"].split(":"))
        h_hasta_h, h_hasta_m = map(int, payload["hastaHora"].split(":"))
        step         = int(payload.get("cadaMinutos", 30))
        limpiar      = bool(payload.get("limpiarPrevio", False))
    except Exception:
        raise HTTPException(status_code=400, detail="Payload inválido")

    if step <= 0 or (60 % (step if step <= 60 else 60)) != 0:
        raise HTTPException(status_code=400, detail="cadaMinutos inválido")

    db = Session()
    try:
        d = f_ini
        total = 0
        while d <= f_fin:
            day_start = datetime.combine(d, time(h_desde_h, h_desde_m))
            day_end   = datetime.combine(d, time(h_hasta_h, h_hasta_m))
            if limpiar:
                db.query(Slot).filter(Slot.medico_id==medicoId,
                                      Slot.inicio>=day_start,
                                      Slot.inicio<day_end).delete(synchronize_session=False)
            t = day_start
            while t < day_end:
                fin = t + timedelta(minutes=step)
                # evita duplicados por la restricción UNIQUE (medico_id, inicio)
                if not db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio==t).first():
                    db.add(Slot(id=str(uuid.uuid4()),
                                medico_id=medicoId, inicio=t, fin=fin, reservado=False))
                    total += 1
                t += timedelta(minutes=step)
            d += timedelta(days=1)
        db.commit()
        return {"ok": True, "slots_creados": total}
    finally:
        db.close()


@app.on_event("startup")
def seed():
    db = Session()
    try:
        today = date.today()
        if not db.query(Slot).first():
            def sembrar(medico, start_h, end_h, step=30):
                start = datetime.combine(today, time(hour=start_h, minute=0))
                end   = datetime.combine(today, time(hour=end_h,   minute=0))
                i = start
                while i < end:
                    db.add(Slot(id=str(uuid.uuid4()),
                                medico_id=medico,
                                inicio=i,
                                fin=i + timedelta(minutes=step),
                                reservado=False))
                    i += timedelta(minutes=step)

            # med-1: 09:00-11:30
            sembrar("med-1", 9, 12, 30)
            # med-2: 14:00-17:00 (ejemplo)
            sembrar("med-2", 14, 17, 30)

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

def _validar_alineacion(dt: datetime, step: int) -> bool:
    return dt.second == 0 and dt.microsecond == 0 and (dt.minute % step == 0)

STEP_MIN = int(os.getenv("STEP_MIN", "30"))

@app.post("/api/agenda/ocupar")
def ocupar(payload: dict = Body(...)):
    medicoId = payload["medicoId"]
    inicio = datetime.fromisoformat(payload["inicio"])
    if not _validar_alineacion(inicio, STEP_MIN):
        raise HTTPException(status_code=400, detail="Hora no alineada al tamaño de slot")

    db = Session()
    try:
        s = db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio==inicio).first()
        if not s:
            raise HTTPException(status_code=404, detail="Slot inexistente")
        if s.reservado:
            raise HTTPException(status_code=409, detail="Slot ya ocupado")
        s.reservado = True
        db.commit()
        return {"ok": True}
    finally:
        db.close()

@app.post("/api/agenda/liberar")
def liberar(payload: dict = Body(...)):
    medicoId = payload["medicoId"]
    inicio = datetime.fromisoformat(payload["inicio"])
    db = Session()
    try:
        s = db.query(Slot).filter(Slot.medico_id==medicoId, Slot.inicio==inicio).first()
        if not s:
            raise HTTPException(status_code=404, detail="Slot inexistente")
        s.reservado = False
        db.commit()
        return {"ok": True}
    finally:
        db.close()
