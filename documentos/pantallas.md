# Pantallas y flujo de navegación — Country Chaos

Responsable: rol 4. Estado: **BORRADOR**.

Convención de endpoints: [EXISTE] existe hoy en el backend · [INCOMPLETO] existe pero le falta algo para esta pantalla · [FALTA] todavía no existe.

## Flujo

```mermaid
flowchart TD
    MENU[Menú principal]
    NUEVA[Nueva partida]
    JUEGO[Juego]
    PAUSA[Pausa]
    FIN[Fin de partida]
    RANK[Ranking]
    HIST[Historia]

    MENU -->|Nueva partida| NUEVA
    MENU -->|Continuar partida: solo si hay una en curso; si está pausada, reanudar| JUEGO
    MENU -->|Ranking| RANK
    MENU -->|Historia| HIST
    NUEVA -->|Empezar: POST /partidas| JUEGO
    NUEVA -->|Volver| MENU
    JUEGO -->|Pausa| PAUSA
    JUEGO -->|Abandonar: terminar 'perdida'| FIN
    JUEGO -->|Sanos = 0 o cura = 100%| FIN
    PAUSA -->|Reanudar| JUEGO
    PAUSA -->|Abandonar: terminar 'perdida'| FIN
    PAUSA -->|Volver al menú| MENU
    FIN -->|Ver ranking| RANK
    FIN -->|Menú| MENU
    RANK -->|Volver| MENU
    HIST -->|Nueva partida| NUEVA
    HIST -->|Volver| MENU
```

---

## 1. Menú principal

- **Muestra:** título del juego y los botones Nueva partida, Ranking e Historia. Si hay una partida en curso (`activa` o `pausada`), muestra además **"Continuar partida"**.
- **El jugador puede:** ir a Nueva partida, Ranking o Historia, o continuar la partida en curso.
- **Endpoints:**
  - [FALTA] `GET /partidas/en-curso`: al abrir el menú. Si responde 200, aparece "Continuar partida"; si responde 404, no aparece.
  - [EXISTE] `POST /partidas/{id}/reanudar`: al pulsar "Continuar partida" con la partida `pausada`, antes de entrar a Juego.
- **Lleva a:** Nueva partida, Juego (con "Continuar partida"), Ranking o Historia.

## 2. Nueva partida

- **Muestra un formulario con:**
  - Nombre del jugador (texto).
  - Tipo de agente, con una línea de cómo se comporta (valores de la tabla del motor):
    - **Virus**: muy contagioso por el aire, síntomas rápidos y muta barato; prefiere el frío. Es fácil de detectar.
    - **Bacteria**: se mueve por el agua; golpea fuerte donde falta agua potable (Quibdó, Buenaventura); prefiere el calor.
    - **Hongo**: lento para contagiar, pero muy resistente al ambiente y a la cura; prefiere el calor.
    - **Parásito**: viaja en mosquitos; fuerte en tierras cálidas y bajas (menos de 1.800 m), casi invisible al principio.
  - Nombre de la enfermedad (texto).
  - Ciudad del paciente cero: lista desplegable con las 22 ciudades del mapa (Bogotá, Medellín, Cali, Barranquilla, Cartagena, Cúcuta, Bucaramanga, Villavicencio, Valledupar, Santa Marta, Ibagué, Montería, Pereira, Manizales, Pasto, Neiva, Popayán, Buenaventura, Armenia, Tumaco, Quibdó, Leticia).
- **El jugador puede:** empezar la partida o volver.
- **Endpoints:**
  - [EXISTE] `GET /contagio/mapa`: llena la lista de ciudades con los nombres exactos, con tildes.
  - [EXISTE] `POST /partidas` con `{jugador, nombre_enfermedad, agente, ciudad_inicial}`.
  - Si responde `409` (ya hay una partida en curso), se muestra el mensaje y se ofrece volver al menú.
- **Lleva a:** Juego (si responde 201) o Menú.

## 3. Juego

- **Muestra:**
  - **Mapa de Colombia** (Leaflet) con las 22 ciudades coloreadas según el % de infectados y las rutas. Las rutas cerradas o restringidas se ven distintas.
  - **Detalle de la ciudad** seleccionada: población, sanos, infectados y muertos.
  - **Indicadores del país:** población total, sanos, infectados, muertos, % de cura y día actual.
  - **Puntos disponibles.**
  - **Panel de mutaciones:** las disponibles con su costo y las ya adquiridas.
  - **Noticias del país:** decisiones del día (cierres de rutas, medidas, nivel de alerta).
- **El jugador puede:** comprar una mutación, seleccionar una ciudad, pausar o abandonar. Los días avanzan solos con un temporizador del frontend (por ejemplo, cada 3 s llama a `avanzar-dia`). El mapa, las cifras y las noticias se actualizan con `fetch` sin recargar la página. Pausa detiene el temporizador.
- **Endpoints:**
  - [EXISTE] `GET /contagio/mapa`: ciudades, rutas, `estado` y `flujo_actual`.
  - [INCOMPLETO] `POST /contagio/avanzar-dia`: devuelve día, ciudades (sanos, infectados, muertos), atributos, `resultado` y `eventos_dia`. **No incluye** puntos, % de cura ni noticias del país, aunque el motor los tiene en memoria. Falta la sección 7 del contrato (el JSON único que recibe el frontend cada día). **Tampoco revisa si la partida está pausada.**
  - [EXISTE] `GET /pais/estado`: nivel de alerta, `cura_pct`, presión social y medidas activas.
  - [EXISTE] `GET /pais/decisiones/{partida_id}`: noticias.
  - [EXISTE] `GET /mutaciones/enfermedades/{id}`: puntos, atributos y mutaciones adquiridas. El `id` es `str(partida_id)`.
  - [EXISTE] `GET /mutaciones/enfermedades/{id}/disponibles`.
  - [EXISTE] `POST /mutaciones/enfermedades/{id}/comprar`.
  - [INCOMPLETO] El nodo `:Enfermedad` en Neo4j todavía no se crea al crear la partida (pendiente con Diana). Hasta entonces, las tres rutas de mutaciones responden 404.
  - [EXISTE] `POST /partidas/{id}/pausar`.
  - [EXISTE] `POST /partidas/{id}/terminar` con `{"resultado": "perdida"}` (botón Abandonar).
- **Lleva a:** Pausa o Fin de partida. Se pasa a Fin cuando `resultado` deja de ser `null` o cuando el jugador abandona.

## 4. Pausa

- **Muestra:** el juego atenuado detrás y tres botones.
- **El jugador puede:** reanudar, abandonar o volver al menú.
- **Endpoints:**
  - [EXISTE] `POST /partidas/{id}/reanudar`.
  - [EXISTE] `POST /partidas/{id}/terminar` con `{"resultado": "perdida"}`.
- **Lleva a:** Juego, Fin de partida o Menú.

## 5. Fin de partida

- **Muestra:** "Ganaste" o "Perdiste", días jugados, muertes totales y mutaciones adquiridas.
- **El jugador puede:** ver el ranking o volver al menú.
- **Endpoints:**
  - [INCOMPLETO] Los datos se arman con el último `POST /contagio/avanzar-dia` (muertes por ciudad) y con `GET /mutaciones/enfermedades/{id}` (mutaciones).
  - [FALTA] `GET /partidas/{id}`: la `Partida` (estado, días, fechas). Rol 4, siguiente paso.
  - [INCOMPLETO] `dia_actual` de la partida queda en 0, porque el motor todavía no llama a `partidas.servicio.guardar_dia()` (pendiente con Thomas).
- **Lleva a:** Ranking o Menú.

## 6. Ranking

- **Muestra:** una tabla con posición, jugador, enfermedad, agente, días y fecha. Solo partidas ganadas, de menos días a más.
- **El jugador puede:** volver al menú.
- **Endpoints:** [EXISTE] `GET /partidas/ranking`, cacheado en Redis por 60 s (`ranking:top10`).
- **Lleva a:** Menú.

## 7. Historia

- **Muestra:** la historia del científico Simón (ver `historia_simon.md`).
- **El jugador puede:** empezar una partida nueva o volver.
- **Endpoints:** ninguno; es texto fijo en el frontend.
- **Lleva a:** Nueva partida o Menú.

---

## Endpoints que faltan para el frontend

| Qué falta | Para qué pantalla | Responsable |
|---|---|---|
| JSON único del estado del día (sección 7 del contrato): ciudades, puntos, `cura_pct`, alerta y noticias | Juego | Thomas (motor) + rol 4 |
| Que `avanzar-dia` rechace partidas pausadas o terminadas | Juego / Pausa | Thomas |
| Crear el nodo `:Enfermedad` con `id = str(partida_id)` | Juego (mutaciones) | Diana |
| `GET /partidas/en-curso`: la partida `activa` o `pausada`, o 404 si no hay. Lee primero la clave `partida:activa` de Redis y solo consulta PostgreSQL si la clave no está | Menú principal ("Continuar partida") | rol 4 (siguiente paso) |
| `GET /partidas/{id}`: la `Partida` | Fin de partida | rol 4 (siguiente paso) |
| Llamada del motor a `guardar_dia` y `terminar` | Fin de partida / Ranking | Thomas |

## Verificación contra el enunciado (sección 6 "La interfaz y la visualización")

| Requisito del enunciado | Dónde se cumple | Estado |
|---|---|---|
| "Al iniciar, el jugador elige el tipo de enfermedad, le pone nombre y escoge la ciudad del paciente cero" | Nueva partida: selector de agente (con una línea por agente), campo de nombre y lista de las 22 ciudades → `POST /partidas` | CUMPLE |
| La tecnología para la lógica y la interfaz es elección del equipo | Todo el juego: React + Vite + Leaflet en el frontend; FastAPI con Neo4j, PostgreSQL y Redis en el backend | CUMPLE |
| Interfaz viva: mapa, cifras y eventos se actualizan mientras transcurre la partida, sin recargar | Juego: temporizador que llama a `avanzar-dia` y actualiza el estado de React con `fetch`; Pausa lo detiene | PARCIAL: Diseñado; `avanzar-dia` aún no devuelve puntos, cura ni noticias (falta la sección 7 del contrato) |
| Amigable y usable: clara, fácil para quien nunca ha jugado, agradable | Nueva partida (cada agente explicado en una línea), Historia (contexto del juego), detalle de ciudad al hacer clic, botones con nombres claros en todas las pantallas | CUMPLE en el diseño; se valida al construir el frontend |
| Menús: principal, nueva partida, selección del tipo de enfermedad, pausa, historial o ranking, historia | Menú principal, Nueva partida (incluye la selección de agente), Pausa, Ranking, Historia | CUMPLE |
| Mapa del país que muestre el avance del contagio | Juego: mapa Leaflet con las ciudades coloreadas por % de infectados y las rutas | CUMPLE |
| Al seleccionar una ciudad, ver su población, sanos, infectados y muertos | Juego: detalle de ciudad | CUMPLE (`avanzar-dia` ya devuelve esos 4 datos por ciudad) |
| Indicadores generales: población total, sanos, infectados, muertos y progreso de la cura | Juego: indicadores del país (sumas de las ciudades + `cura_pct` de `GET /pais/estado`) | CUMPLE |
| Los puntos disponibles para mutar | Juego: puntos disponibles (`GET /mutaciones/enfermedades/{id}`) | PARCIAL: Falta que se cree el nodo `:Enfermedad` (Diana) |
| Panel de mutaciones: qué puede comprar y qué ya adquirió | Juego: panel de mutaciones (`/disponibles` y `mutaciones_adquiridas`) | PARCIAL: Mismo pendiente de Diana |
| Noticias o eventos del país durante la partida | Juego: noticias (`GET /pais/decisiones/{partida_id}`) | CUMPLE |
