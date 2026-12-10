# Country Chaos

Juego por turnos de propagación de una enfermedad en Colombia. Proyecto grupal.

- **Backend:** Python + FastAPI
- **Frontend:** React + Vite + Leaflet
- **Bases de datos:** Neo4j, PostgreSQL y Redis (en Docker)

---

## Requisitos

- Docker y Docker Compose
- Python 3.12 o superior (en Ubuntu/Debian, también el paquete `python3-venv`)
- Node.js 20.19 o superior en la rama 20, o 22.12 o superior (lo pide Vite 8)
- Git

---

## Estructura del repositorio

```
country-chaos/
├── docker-compose.yml   ← levanta Neo4j, PostgreSQL, Redis y Adminer
├── .env.example         ← plantilla de variables (copiar a .env)
├── CONTRATO.md          ← nombres, formatos y endpoints acordados entre todos
├── documentos/          ← documento de diseño y diagramas
├── backend/
│   ├── requirements.txt
│   ├── scripts/         ← scripts de carga de datos
│   └── app/
│       ├── main.py      ← crea la app, abre/cierra conexiones, /health
│       ├── comun/       ← config.py (lee el .env) y conexiones.py
│       ├── contagio/
│       ├── mutaciones/
│       ├── pais/
│       └── partidas/
└── frontend/
    └── src/
        ├── pantallas/   ← una pantalla por vista (menú, juego, ranking…)
        └── componentes/ ← paneles y piezas reutilizables
```

---

## Cómo levantar el proyecto

Todos los comandos se corren desde la raíz del repo, salvo donde se indica otra carpeta.

### 1. Clonar y configurar variables

```bash
git clone <url-del-repo>
cd country-chaos
cp .env.example .env
```

Si ya tienes un PostgreSQL instalado en tu computador, cambia `POSTGRES_PORT` en tu `.env` (por ejemplo a `5434`), porque el 5432 estará ocupado.

### 2. Levantar las bases de datos

```bash
docker compose up -d
docker compose ps
```

Deben aparecer 4 contenedores corriendo: `postgres`, `neo4j`, `redis` y `adminer`. La primera vez tarda porque descarga las imágenes.

### 3. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

El entorno virtual (`.venv`) hay que activarlo cada vez que abras una terminal nueva para trabajar en el backend.

### 3.1 Crear las tablas

**Antes de levantar el backend.** En la misma terminal, con los contenedores arriba y el venv activado, desde `backend/`:

```bash
python -m scripts.crear_tablas
```

**Crea también las tablas del país (`decisiones_pais` e `historial_pais_dia`)**, porque tienen FK a `partidas` y deben crearse después de ella.

Imprime las 7 tablas de PostgreSQL. Se puede correr varias veces sin borrar ni duplicar nada. Si te lo saltas, el backend arranca igual pero avisa en la consola que faltan las tablas, y no deja crear partidas.

### 3.2 Levantar el backend

En la misma terminal:

```bash
uvicorn app.main:app --reload
```

Esta terminal queda ocupada con el servidor. **Los pasos 4 y 4.1 van en otra terminal**: entra a `backend/` y activa el venv (`source .venv/bin/activate`).

### 4. Cargar el mapa en Neo4j

En la otra terminal, con el venv activado, desde `backend/`:

```bash
python -m scripts.cargar_mapa
```

Debe imprimir `22` (ciudades) y `138` (rutas). Se puede correr varias veces sin duplicar nada.

> **Ojo:** reinicia `flujo_actual` y `estado` de todas las rutas. No lo corras en medio de una partida.

### 4.1 Cargar el árbol de mutaciones

**Obligatorio antes de crear partidas**: sin el árbol, `POST /partidas` responde `409`. Con el backend corriendo:

```bash
curl -X POST http://localhost:8000/mutaciones/arbol/cargar
```

También se puede desde http://localhost:8000/docs. Debe responder `"cumple_criterios": true`. Se puede correr varias veces.

### 5. Frontend

En otra terminal:

```bash
cd frontend
npm ci
npm run dev
```

`npm ci` instala exactamente las versiones de `package-lock.json` y no lo modifica.

---

## Verificar que todo funciona

| Qué | Dirección | Datos de acceso |
|---|---|---|
| Estado del backend y las 3 bases | http://localhost:8000/health | — |
| Documentación interactiva de la API | http://localhost:8000/docs | — |
| Neo4j (navegador del grafo) | http://localhost:7474 | usuario `neo4j`, clave del `.env` |
| Adminer (tablas de PostgreSQL) | http://localhost:8080 | sistema PostgreSQL, servidor `postgres`, usuario/clave/base del `.env` |
| Frontend | http://localhost:5173 | — |

`/health` debe responder:

```json
{"neo4j": "ok", "postgres": "ok", "redis": "ok"}
```

Si una base muestra un error en lugar de `"ok"`, revisa que su contenedor esté arriba (`docker compose ps`) y tu `.env`.

Para probar Redis desde la consola:

```bash
docker compose exec redis redis-cli ping    # responde PONG
```

### Demo de la caché del ranking

Desde `backend/`, con el venv activado y sin ninguna partida en curso:

```bash
python -m scripts.demo_cache          # 30 partidas de prueba
python -m scripts.demo_cache 20000    # 20.000 partidas
```

Compara el ranking leído desde PostgreSQL y desde Redis, muestra el TTL y la invalidación, y al final borra los datos que creó.

---

## Convenciones del backend

### Capas de cada módulo

Cada carpeta de `app/` (contagio, mutaciones, pais, partidas) tiene los mismos archivos:

| Archivo | Qué va |
|---|---|
| `router.py` | Endpoints: recibe la petición, llama al servicio y devuelve la respuesta |
| `esquemas.py` | Clases de Pydantic que describen los JSON de entrada y salida |
| `servicio.py` | Reglas del juego. Sin Cypher ni SQL directos |
| `repositorio.py` | Consultas a Neo4j, PostgreSQL y Redis, incluido el caché |

Un módulo que necesita algo de otro llama a su **servicio**, nunca a su repositorio.

### Usar las conexiones

Importa el **módulo**, no las variables sueltas:

```python
from app.comun import conexiones        # bien

conexiones.driver_neo4j
conexiones.conexion_pg
conexiones.cliente_redis
```

```python
from app.comun.conexiones import driver_neo4j   # mal: queda en None
```

Las conexiones se abren al arrancar uvicorn, después de los imports, así que importar la variable directamente guarda el `None` inicial.

### Endpoints con `def`, no `async def`

Los drivers de Neo4j, psycopg y redis son síncronos. Los endpoints que consultan bases de datos se definen con `def` para no bloquear el servidor.

### Correr scripts

Siempre desde `backend/` y como módulo, para que funcionen los imports de `app`:

```bash
python -m scripts.cargar_mapa
```

---

## Flujo de trabajo con Git

- Nadie sube directo a `main`.
- Cada uno trabaja en su rama (por ejemplo `contagio`, `mutaciones`, `pais`, `partidas`).
- Los cambios entran a `main` por *pull request*, revisado por alguien de otra funcionalidad.
- Antes de empezar a trabajar: `git pull origin main`.
- Nunca subir el `.env`.

---

## Problemas comunes

| Error | Causa | Solución |
|---|---|---|
| `address already in use` al hacer `docker compose up` | Otro programa o contenedor usa ese puerto | Cambia el puerto en tu `.env` (`POSTGRES_PORT`) o detén el otro contenedor (`docker ps`, `docker stop <nombre>`) |
| `ensurepip is not available` al crear el `.venv` | Falta el paquete de entornos virtuales | `sudo apt install python3-venv` (o la versión que indique el error) |
| `No module named fastapi` | El `.venv` no está activado | `source .venv/bin/activate` |
| `No module named 'app'` | Se ejecutó desde otra carpeta | Correr desde `backend/` y con `python -m` |
| Adminer: `could not translate host name "db"` | Servidor mal escrito | En Server escribe `postgres` |
| `password authentication failed` en Postgres | Cambiaste el `.env` después de crear el contenedor | Postgres solo lee las credenciales la primera vez. Borra el volumen: `docker compose down -v` (borra los datos) y vuelve a levantar |