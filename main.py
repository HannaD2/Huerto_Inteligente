from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import os
import redis
import psycopg2
import hashlib
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DatosPeticion(BaseModel):
    pregunta: str
    imagen_base64: str

# --- CONFIGURACIÓN INTELIGENTE DE CONEXIONES ---
# Leemos las URLs del archivo .env o usamos unas por defecto
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://postgres:postgres@localhost:5432/postgres")

# DETECTOR MÁGICO: Si NO existe el archivo "/.dockerenv", significa que estamos en Windows local.
# Entonces, cambiamos los nombres de los contenedores por "localhost" para que no explote.
if not os.path.exists("/.dockerenv"):
    POSTGRES_URL = POSTGRES_URL.replace("@db:", "@localhost:")
    REDIS_URL = REDIS_URL.replace("redis://redis:", "redis://localhost:")

# 1. Conectamos a Redis (Memoria a corto plazo)
conexion_redis = redis.from_url(REDIS_URL, decode_responses=True)

# 2. Conectamos a PostgreSQL (Memoria a largo plazo)
def obtener_conexion_db():
    return psycopg2.connect(POSTGRES_URL)

@app.post("/preguntar/")
def hacer_pregunta(datos: DatosPeticion):
    
    # --- REDIS: BUSCAMOS SI YA EXISTE LA RESPUESTA ---
    id_unico = hashlib.md5(f"{datos.pregunta}{datos.imagen_base64[:50]}".encode()).hexdigest()
    
    try:
        respuesta_guardada = conexion_redis.get(id_unico)
        if respuesta_guardada:
            print("¡Respuesta recuperada desde Redis ultrarrápido!")
            return {"respuesta_ia": respuesta_guardada}
    except Exception as e:
        print(f"Aviso: No se pudo conectar a Redis, continuando sin caché. Error: {e}")

    # --- SI NO EXISTE, LLAMAMOS A LA IA ---

    # OLLAMA (Llama corriendo LOCAL en tu máquina, sin costo):
    #   url_openai = "http://ollama:11434/api/chat"   (si está en Docker Compose)
    #   url_openai = "http://localhost:11434/api/chat" (si corre directo en tu PC)
    #   ⚠ Ollama usa un formato de payload diferente (ver README).
    #   No necesita api_key — puedes dejar el header Authorization vacío o quitarlo.
    #
    url_openai = "https://api.openai.com/v1/chat/completions"
    api_key = os.getenv("OPENAI_API_KEY")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        # OLLAMA: cambiar al nombre del modelo que hayas descargado, por ejemplo:
        #   "model": "llama3.2-vision"   (soporta imágenes, requiere ~6 GB de VRAM)
        #   "model": "llama3.2"          (solo texto, más ligero)
        #   ⚠ Ollama además requiere cambiar la estructura entera del payload (ver README).
        #
        "model": "gpt-5.4-nano",
        "messages": [
            {"role": "system", "content": "Eres un botánico experto, breve y muy amable."},
            {"role": "user", "content": (
                [
                    {"type": "text", "text": datos.pregunta},
                    #  OLLAMA: las imágenes se pasan como lista "images" aparte,
                    #   NO dentro de "content". Ver README para el payload completo de Ollama.
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{datos.imagen_base64}"}}
                ] if datos.imagen_base64
                else datos.pregunta
            )}
        ],
        # OPCIÓN B — OLLAMA: usa "options": {"num_predict": 512} en lugar de este campo
        "max_completion_tokens": 512,
        "temperature": 0.7,
        "stream": False
    }


    try:
        respuesta = requests.post(url_openai, headers=headers, json=payload)
        if not respuesta.ok:
            detalle_error = respuesta.json()
            print(f"Error de OpenAI ({respuesta.status_code}): {detalle_error}")
            return {"error": f"OpenAI respondió {respuesta.status_code}: {detalle_error}"}
        mensaje_ia = respuesta.json()["choices"][0]["message"]["content"]
        
        # --- REDIS: GUARDAMOS LA NUEVA RESPUESTA ---
        try:
            conexion_redis.setex(id_unico, 3600, mensaje_ia)
        except:
            pass # Si Redis falla, ignoramos y seguimos
        
        # --- POSTGRESQL: GUARDAMOS EN EL HISTORIAL ---
        # Aseguramos que la imagen nunca viaje como nula
        texto_imagen = "imagen_adjunta" if datos.imagen_base64 else "sin_imagen"

        conexion_db = obtener_conexion_db()
        cursor = conexion_db.cursor()
        
        consulta_sql = """
            INSERT INTO diagnosticos (url_imagen, pregunta_usuario, respuesta_ia) 
            VALUES (%s, %s, %s);
        """
        cursor.execute(consulta_sql, (texto_imagen, datos.pregunta, mensaje_ia))
        conexion_db.commit() 
        
        cursor.close()
        conexion_db.close()
        # ---------------------------------------------

        return {"respuesta_ia": mensaje_ia}
        
    except Exception as e:
        return {"error": f"Hubo un problema: {str(e)}"}