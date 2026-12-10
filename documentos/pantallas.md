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
    JUEGO -->|Pausa: botón fijo arriba al centro| PAUSA
    JUEGO -->|Sanos ≤ 5 % o cura = 100%| FIN
    PAUSA -->|Reanudar| JUEGO
    PAUSA -->|Abandonar: terminar 'perdida'| FIN
    PAUSA -->|Volver al menú| MENU
    FIN -->|Ver mapa final| JUEGO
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
  - [EXISTE] `GET /partidas/en-curso`: al abrir el menú. Si responde 200, aparece "Continuar partida"; si responde 404, no aparece.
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
- **El jugador puede:** comprar una mutación, seleccionar una ciudad, avanzar un día con el botón **"Avanzar día"** o pausar con el botón fijo arriba al centro (abandonar se hace desde la pausa). Cada clic en "Avanzar día" llama a `avanzar-dia`, y el mapa, las cifras y las noticias se actualizan con `fetch` sin recargar la página. El botón se desactiva cuando la partida termina.
- **Endpoints:**
  - [EXISTE] `GET /contagio/mapa`: ciudades, rutas, `estado` y `flujo_actual`.
  - [EXISTE] `POST /contagio/avanzar-dia`: devuelve `EstadoPartida` (sección 7 del contrato): día, ciudades, atributos, `resultado`, `eventos_dia` y `pais` (alerta, `cura_pct` y decisiones del día). Responde `409` si la partida está pausada o terminó. Los puntos no vienen aquí: el panel de mutaciones los pide a `GET /mutaciones/enfermedades/{id}`.
  - [EXISTE] `GET /pais/estado`: nivel de alerta, `cura_pct`, presión social y medidas activas.
  - [EXISTE] `GET /pais/decisiones/{partida_id}`: noticias.
  - [EXISTE] `GET /mutaciones/enfermedades/{id}`: puntos, atributos y mutaciones adquiridas. El `id` es `str(partida_id)`.
  - [EXISTE] `GET /mutaciones/enfermedades/{id}/disponibles`.
  - [EXISTE] `POST /mutaciones/enfermedades/{id}/comprar`.
- **Lleva a:** Pausa o Fin de partida. Se pasa a Fin cuando `resultado` deja de ser `null`.

## 4. Pausa

- **Muestra:** el juego atenuado detrás y tres botones.
- **El jugador puede:** reanudar, abandonar (pide confirmación: la partida cuenta como perdida) o volver al menú con la partida pausada.
- **Endpoints:**
  - [EXISTE] `POST /partidas/{id}/pausar`: al abrir la pausa.
  - [EXISTE] `POST /partidas/{id}/reanudar`.
  - [EXISTE] `POST /partidas/{id}/terminar` con `{"resultado": "perdida"}`.
- **Lleva a:** Juego, Fin de partida o Menú.

## 5. Fin de partida

- **Muestra:** una hoja encima del mapa con el resultado ("Caso cerrado" si ganó, "Cura hallada" si perdió, "Abandonada" si abandonó desde la pausa), el día, las muertes totales y las mutaciones adquiridas.
- **El jugador puede:** ver el mapa final, ver el ranking o volver al menú. Con el mapa final a la vista, "Avanzar día" queda desactivado y el botón fijo de arriba lleva al menú.
- **Endpoints:**
  - [EXISTE] Muertes totales: suma de `muertos` de las ciudades del último `EstadoPartida`.
  - [EXISTE] `GET /mutaciones/enfermedades/{id}`: las mutaciones adquiridas; sigue respondiendo después de terminar la partida.
  - [EXISTE] `dia_actual` de la partida se actualiza cada día: el motor llama a `partidas.servicio.guardar_dia()`.
- **Lleva a:** Juego (mapa final), Ranking o Menú.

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

## Verificación contra el enunciado (sección 6 "La interfaz y la visualización")

| Requisito del enunciado | Dónde se cumple | Estado |
|---|---|---|
| "Al iniciar, el jugador elige el tipo de enfermedad, le pone nombre y escoge la ciudad del paciente cero" | Nueva partida: selector de agente (con una línea por agente), campo de nombre y lista de las 22 ciudades → `POST /partidas` | CUMPLE |
| La tecnología para la lógica y la interfaz es elección del equipo | Todo el juego: React + Vite + Leaflet en el frontend; FastAPI con Neo4j, PostgreSQL y Redis en el backend | CUMPLE |
| Interfaz viva: mapa, cifras y eventos se actualizan mientras transcurre la partida, sin recargar | Juego: el botón "Avanzar día" llama a `avanzar-dia` y actualiza el estado de React con `fetch`; mapa, cifras, cura y noticias cambian sin recargar | CUMPLE |
| Amigable y usable: clara, fácil para quien nunca ha jugado, agradable | Nueva partida (cada agente explicado en una línea), Historia (contexto del juego), detalle de ciudad al hacer clic, botones con nombres claros en todas las pantallas | CUMPLE en el diseño; se valida al construir el frontend |
| Menús: principal, nueva partida, selección del tipo de enfermedad, pausa, historial o ranking, historia | Menú principal, Nueva partida (incluye la selección de agente), Pausa, Ranking, Historia | CUMPLE |
| Mapa del país que muestre el avance del contagio | Juego: mapa Leaflet con las ciudades coloreadas por % de infectados y las rutas | CUMPLE |
| Al seleccionar una ciudad, ver su población, sanos, infectados y muertos | Juego: detalle de ciudad | CUMPLE (`avanzar-dia` ya devuelve esos 4 datos por ciudad) |
| Indicadores generales: población total, sanos, infectados, muertos y progreso de la cura | Juego: indicadores del país (sumas de las ciudades + `cura_pct` de `estado.pais`) | CUMPLE |
| Los puntos disponibles para mutar | Juego: puntos disponibles en el panel de mutaciones (`GET /mutaciones/enfermedades/{id}`) | CUMPLE |
| Panel de mutaciones: qué puede comprar y qué ya adquirió | Juego: panel de mutaciones (`/disponibles` y `mutaciones_adquiridas`) | CUMPLE |
| Noticias o eventos del país durante la partida | Juego: noticias (`GET /pais/decisiones/{partida_id}`) | CUMPLE |
