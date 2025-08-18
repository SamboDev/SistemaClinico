import os, json, threading, uuid
from datetime import datetime
import pika
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.orm import sessionmaker, declarative_base

PORT = int(os.getenv("PORT","3003"))
DB_PATH = os.getenv("DB_PATH","/data/ms_notificaciones.db")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:3000").split(",")]
AMQP_URL = os.getenv("AMQP_URL","")
EVENTS_EXCHANGE = os.getenv("EVENTS_EXCHANGE","citas.events")
EVENTS_QUEUE = os.getenv("EVENTS_QUEUE","notificaciones.citas")
EVENTS_BINDINGS = [s.strip() for s in os.getenv("EVENTS_BINDINGS","cita.*").split(",") if s.strip()]
PREFETCH_COUNT = int(os.getenv("PREFETCH_COUNT","10"))

DATABASE_URL = f"sqlite:////{DB_PATH.lstrip('/')}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class Notificacion(Base):
    __tablename__ = "notificacion"
    id = Column(String, primary_key=True)
    tipo = Column(String, nullable=False)
    referencia_id = Column(String, nullable=True)
    titulo = Column(String, nullable=False)
    mensaje = Column(Text, nullable=False)
    meta = Column(Text, nullable=True)  # <--- antes se llamaba 'metadata'
    creado_en = Column(DateTime, nullable=False, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)

app = FastAPI(title="ms-notificaciones")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/notificaciones")
def listar(tipo: str | None = None, limit: int = 50, offset: int = 0):
    db = Session()
    try:
        q = db.query(Notificacion)
        if tipo: q = q.filter(Notificacion.tipo==tipo)
        q = q.order_by(Notificacion.creado_en.desc()).offset(offset).limit(limit)
        items = q.all()
        return [{
    "id": n.id, "tipo": n.tipo, "referenciaId": n.referencia_id,
    "titulo": n.titulo, "mensaje": n.mensaje,
    "metadata": json.loads(n.meta) if n.meta else None,   # <--- aquí
    "creadoEn": n.creado_en.isoformat()
} for n in items]

    finally:
        db.close()

def _consume():
    if not AMQP_URL:
        print("[WARN] AMQP_URL vacío: consumidor deshabilitado")
        return
    while True:
        try:
            params = pika.URLParameters(AMQP_URL)
            conn = pika.BlockingConnection(params)
            ch = conn.channel()
            ch.exchange_declare(exchange=EVENTS_EXCHANGE, exchange_type="topic", durable=True)
            ch.queue_declare(queue=EVENTS_QUEUE, durable=True)
            for rk in EVENTS_BINDINGS:
                ch.queue_bind(queue=EVENTS_QUEUE, exchange=EVENTS_EXCHANGE, routing_key=rk)
            ch.basic_qos(prefetch_count=PREFETCH_COUNT)

            def callback(ch_, method, properties, body):
                try:
                    payload = json.loads(body.decode("utf-8"))
                    db = Session()
                    n = Notificacion(
    id=str(uuid.uuid4()),
    tipo=method.routing_key,
    referencia_id=payload.get("citaId"),
    titulo=f"Evento: {method.routing_key}",
    mensaje=json.dumps(payload, ensure_ascii=False),
    meta=json.dumps(payload, ensure_ascii=False),   # <--- aquí
    creado_en=datetime.utcnow()
)

                    db.add(n); db.commit(); db.close()
                    ch_.basic_ack(delivery_tag=method.delivery_tag)
                except Exception as e:
                    print("Error procesando mensaje:", e)
                    ch_.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

            ch.basic_consume(queue=EVENTS_QUEUE, on_message_callback=callback, auto_ack=False)
            print("[*] Consumidor listo en RabbitMQ.")
            ch.start_consuming()
        except Exception as e:
            print("Consumidor reconectando por error:", e)

@app.on_event("startup")
def start_consumer():
    t = threading.Thread(target=_consume, daemon=True)
    t.start()
