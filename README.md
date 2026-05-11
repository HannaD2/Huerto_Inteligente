# 🌿 Werto IA — Asistente Botánico Inteligente

Aplicación web de diagnóstico de plantas mediante visión por computadora e Inteligencia Artificial. Sube una foto de tu planta y recibe un diagnóstico rápido y recomendaciones personalizadas de un botánico virtual.

---

## 🛠️ Stack tecnológico

| Capa | Tecnología |
|---|---|
| Frontend | HTML + CSS + JavaScript (Nginx) |
| Backend | Python · FastAPI |
| IA | OpenAI API (`gpt-5.4-nano`) |
| Caché | Redis |
| Base de datos | PostgreSQL 15 |
| Infraestructura | Docker · Docker Compose |

---

## ✅ Requisitos previos

Antes de empezar, asegúrate de tener instalado:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (incluye Docker Compose)
- Git
- Una **API Key de OpenAI** → [platform.openai.com/api-keys](https://platform.openai.com/api-keys)

---

## 🚀 Guía de instalación paso a paso

### 1. Clona el repositorio

```bash
git clone https://github.com/HannaD2/Huerto_Inteligente.git
cd werto_ia
```

### 2. Crea entorno virtual e instalar dependencias

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -r ./requirements.txt
```

### 3. Crea el archivo `.env`

En la raíz del proyecto crea un archivo llamado exactamente `.env` con el siguiente contenido:

```env
OPENAI_API_KEY="sk-proj-TU_CLAVE_AQUI"

POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/postgres
REDIS_URL=redis://localhost:6380/0
```

### 4. Levanta el proyecto con Docker

```bash
docker-compose up --build
```

La primera vez tardará unos minutos mientras descarga las imágenes de Docker y construye el backend.

### 5. Abre la aplicación

Una vez que veas en la terminal:

```
backend-1  | INFO: Uvicorn running on http://0.0.0.0:8000
frontend-1 | ...
```

Abre tu navegador en:

```
http://localhost
```

---

## 📁 Estructura del proyecto

```
Huerto-inteligente/
├── main.py              # Backend FastAPI (lógica de IA, Redis, PostgreSQL)
├── index.html           # Frontend (interfaz del chat)
├── docker-compose.yml   # Orquestación de contenedores
├── Dockerfile           # Imagen del backend Python
├── init.sql             # Script de inicialización de la base de datos
├── requirements.txt     # Dependencias de Python
└── .env                 # Variables de entorno
```

---

## ⚙️ Variables de entorno

| Variable | Descripción | Ejemplo |
|---|---|---|
| `OPENAI_API_KEY` | Tu clave de la API de OpenAI | `sk-proj-...` |
| `POSTGRES_URL` | URL de conexión a PostgreSQL (uso local) | `postgresql://postgres:postgres@localhost:5432/postgres` |
| `REDIS_URL` | URL de conexión a Redis (uso local) | `redis://localhost:6380/0` |

> Las URLs de `POSTGRES_URL` y `REDIS_URL` en el `.env` se usan solo si corres el backend **fuera de Docker**.  
> Dentro de Docker Compose los servicios se comunican por nombre de contenedor (`db`, `redis`), lo cual ya está configurado automáticamente en `docker-compose.yml`.

---

## 🛑 Detener el proyecto

```bash
# Detener sin borrar datos
docker-compose down

# Detener Y borrar la base de datos (volumen)
docker-compose down -v
```

---

## 🗄️ Consultar datos (opcional)

**Ver historial en PostgreSQL:**
```bash
docker exec -it huerto-inteligente-db-1 psql -U postgres -c "SELECT id, pregunta_usuario, created_at FROM diagnosticos ORDER BY id DESC LIMIT 10;"
```

**Ver caché en Redis:**
```bash
docker exec -it huerto-inteligente-redis-1 redis-cli KEYS "*"
docker exec -it huerto-inteligente-redis-1 redis-cli GET "<key>"
docker exec -it huerto-inteligente-redis-1 redis-cli TTL "<key>"
```



---

## 🦙 Migrar a un modelo Llama (opcional)

Si quieres usar un modelo **Llama** en lugar de OpenAI, tienes dos opciones:

---

### Ollama 

Ollama corre el modelo **en tu propia máquina**. Requiere suficiente RAM/VRAM y tiene un formato de API diferente.

**Requisitos:**
- [Descargar Ollama](https://ollama.com/download)
- Para visión: `ollama pull llama3.2-vision` (~5 GB)
- Solo texto: `ollama pull llama3.2` (~2 GB)

**1. En `main.py`, cambia la URL y el modelo:**
```python
# Si corres el backend directamente en tu PC:
url_openai = "http://localhost:11434/api/chat"

# Si el backend está en Docker Compose, agrega el servicio ollama
# al docker-compose.yml y usa:
url_openai = "http://ollama:11434/api/chat"

# Modelo:
"model": "llama3.2-vision"
```

**2. El payload de Ollama tiene una estructura diferente:**
```python
# Reemplaza el payload completo por este formato:
payload = {
    "model": "llama3.2-vision",
    "messages": [
        {"role": "system", "content": "Eres un botánico experto, breve y muy amable."},
        {"role": "user", "content": datos.pregunta,
         # Las imágenes van como lista separada, NO dentro de content:
         **({"images": [datos.imagen_base64]} if datos.imagen_base64 else {})}
    ],
    "stream": False,
    "options": {"num_predict": 512, "temperature": 0.7}
}
# La respuesta también cambia: datos.json()["message"]["content"]
```

**3. Si lo agregas a Docker Compose**, añade este servicio:
```yaml
  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama

volumes:
  ollama_data:
```

> ⚠️ Sin GPU dedicada, los modelos de visión son muy lentos en CPU (puede tardar minutos por respuesta).

---

### Comparativa rápida

| | OpenAI | Groq (Llama) | Ollama (Llama) |
|---|---|---|---|
| Costo | De pago | Gratis (con límites) | Gratis |
| Velocidad | ⚡ Muy rápido | ⚡ Muy rápido | 🐢 Depende de tu PC |
| Privacidad | Datos en la nube | Datos en la nube | 🔒 100% local |
| Cambios en código | — | Mínimos (3 líneas) | Payload completo |
| Soporte de visión | ✅ | ✅ | ✅ (llama3.2-vision) |
