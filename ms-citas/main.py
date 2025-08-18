import os, uuid, json
from datetime import datetime, timedelta
import requests, pika
from fastapi import FastAPI, HTTPException, Header, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.orm import sessionmaker, declarative_base

PORT = int(os.getenv("PORT","3002"))
DB_PATH = os.getenv("DB_PATH","/data/ms_citas.db")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:3000").split(",")]
AGENDA_URL = os.getenv("AGENDA_URL","http://ms-agenda:3001/api/agenda")
AMQP_URL = os.getenv("AMQP_URL","")
EVENTS_EXCHANGE = os.getenv("EVENTS_EXCHANGE","citas.events")
DURACION_MINUTOS = int(os.getenv("DURACION_MINUTOS","30"))

DATABASE_URL = f"sqlite:////{DB_PATH.lstrip('/')}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class Cita(Base):
    __tablename__ = "cita"
    id = Column(String, primary_key=True)
    paciente_nombre = Column(String, nullable=False)
    medico_id = Column(String, nullable=False, index=True)
    especialidad_id = Column(String, nullable=False)
    inicio = Column(DateTime, nullable=False, index=True)
    fin = Column(DateTime, nullable=False)
    estado = Column(String, nullable=False, default="AGENDADA")
    motivo_cancelacion = Column(Text, nullable=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ms-citas")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def publish_event(routing_key: str, payload: dict):
    if not AMQP_URL:
        print("[WARN] AMQP_URL vacío: no se publica evento.")
        return
    params = pika.URLParameters(AMQP_URL)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()
    ch.exchange_declare(exchange=EVENTS_EXCHANGE, exchange_type="topic", durable=True)
    ch.basic_publish(exchange=EVENTS_EXCHANGE, routing_key=routing_key, body=json.dumps(payload).encode("utf-8"))
    conn.close()

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/citas")
def listar(medicoId: str | None = None, estado: str | None = None, limit: int = 50, offset: int = 0):
    db = Session()
    try:
        q = db.query(Cita)
        if medicoId: q = q.filter(Cita.medico_id==medicoId)
        if estado: q = q.filter(Cita.estado==estado)
        q = q.order_by(Cita.inicio.desc()).offset(offset).limit(limit)
        return [{"id":c.id,"pacienteNombre":c.paciente_nombre,"medicoId":c.medico_id,"especialidadId":c.especialidad_id,"inicio":c.inicio.isoformat(),"fin":c.fin.isoformat(),"estado":c.estado} for c in q.all()]
    finally:
        db.close()

@app.post("/api/citas", status_code=201)
def crear(payload: dict = Body(...), Idempotency_Key: str | None = Header(default=None)):
    # payload: { "pacienteNombre": "...", "medicoId":"...", "especialidadId":"...", "inicio":"2025-08-20T09:00:00" }
    db = Session()
    try:
        inicio = datetime.fromisoformat(payload["inicio"])
        fin = inicio + timedelta(minutes=DURACION_MINUTOS)

        # Ocupar slot en ms-agenda
        r = requests.post(f"{AGENDA_URL}/ocupar", json={"medicoId": payload["medicoId"], "inicio": inicio.isoformat()}, timeout=5)
        if r.status_code != 200 or r.json().get("error"):
            raise HTTPException(status_code=422, detail="Slot ocupado o inexistente")

        c = Cita(
            id=str(uuid.uuid4()),
            paciente_nombre=payload["pacienteNombre"],
            medico_id=payload["medicoId"],
            especialidad_id=payload["especialidadId"],
            inicio=inicio, fin=fin, estado="AGENDADA"
        )
        db.add(c); db.commit(); db.refresh(c)

        publish_event("cita.agendada", {
            "citaId": c.id, "pacienteNombre": c.paciente_nombre, "medicoId": c.medico_id,
            "especialidadId": c.especialidad_id, "inicio": c.inicio.isoformat(), "fin": c.fin.isoformat()
        })
        return {"id":c.id,"pacienteNombre":c.paciente_nombre,"medicoId":c.medico_id,"especialidadId":c.especialidad_id,"inicio":c.inicio.isoformat(),"fin":c.fin.isoformat(),"estado":c.estado}
    finally:
        db.close()

@app.patch("/api/citas/{id}")
def reprogramar(id: str, nuevoInicio: str):
    nuevo = datetime.fromisoformat(nuevoInicio)
    db = Session()
    try:
        c = db.query(Cita).get(id)
        if not c: raise HTTPException(status_code=404, detail="Cita no encontrada")

        # liberar viejo y ocupar nuevo
        requests.post(f"{AGENDA_URL}/liberar", json={"medicoId": c.medico_id, "inicio": c.inicio.isoformat()}, timeout=5)
        r = requests.post(f"{AGENDA_URL}/ocupar", json={"medicoId": c.medico_id, "inicio": nuevo.isoformat()}, timeout=5)
        if r.status_code != 200 or r.json().get("error"):
            # intentar reocupar viejo
            requests.post(f"{AGENDA_URL}/ocupar", json={"medicoId": c.medico_id, "inicio": c.inicio.isoformat()}, timeout=5)
            raise HTTPException(status_code=422, detail="Nuevo slot no disponible")

        c.inicio = nuevo
        c.fin = nuevo + (c.fin - c.inicio)
        c.estado = "REPROGRAMADA"
        db.commit(); db.refresh(c)

        publish_event("cita.reprogramada", {"citaId": c.id, "nuevoInicio": c.inicio.isoformat()})
        return {"id":c.id,"pacienteNombre":c.paciente_nombre,"medicoId":c.medico_id,"especialidadId":c.especialidad_id,"inicio":c.inicio.isoformat(),"fin":c.fin.isoformat(),"estado":c.estado}
    finally:
        db.close()

@app.delete("/api/citas/{id}")
def cancelar(id: str, motivo: str = "Sin motivo"):
    db = Session()
    try:
        c = db.query(Cita).get(id)
        if not c: raise HTTPException(status_code=404, detail="Cita no encontrada")
        c.estado = "CANCELADA"; c.motivo_cancelacion = motivo
        db.commit(); db.refresh(c)
        requests.post(f"{AGENDA_URL}/liberar", json={"medicoId": c.medico_id, "inicio": c.inicio.isoformat()}, timeout=5)
        publish_event("cita.cancelada", {"citaId": c.id, "motivo": motivo})
        return {"ok": True, "id": c.id}
    finally:
        db.close()
