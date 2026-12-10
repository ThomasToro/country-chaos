# Diseño — Rol 4: Partidas y plataforma

Módulo `backend/app/partidas/`. Este documento describe lo que ya está implementado.

---

## 1. PostgreSQL

### Para qué se usa

PostgreSQL guarda lo que tiene que sobrevivir a la partida: quién jugó, cómo terminó cada partida y la evolución día a día (por ciudad y de la partida). De ahí sale el ranking. El estado "vivo" de la partida en curso (sanos e infectados de cada ciudad durante el día) vive en memoria, en el motor.

### Modelo entidad-relación

```mermaid
erDiagram
    jugadores ||--o{ partidas : juega
    partidas ||--|| enfermedades : tiene
    partidas ||--o{ historial_ciudad_dia : registra
    partidas ||--o{ historial_partida_dia : registra
    partidas ||--o{ decisiones_pais : registra
    partidas ||--o{ historial_pais_dia : registra

    jugadores {
        SERIAL id PK
        TEXT nombre UK
        TIMESTAMP creado_en
    }
    partidas {
        SERIAL id PK
        INT jugador_id FK
        TEXT estado
        INT dia_actual
        TEXT ciudad_inicial
        TIMESTAMP creado_en
        TIMESTAMP terminada_en
    }
    enfermedades {
        SERIAL id PK
        INT partida_id FK,UK
        TEXT nombre
        TEXT agente
    }
    historial_ciudad_dia {
        INT partida_id PK,FK
        INT dia PK
        TEXT ciudad PK
        INT sanos
        INT infectados
        INT muertos
    }
    historial_partida_dia {
        INT partida_id PK,FK
        INT dia PK
        INT puntos_ganados
        INT puntos_disponibles
        NUMERIC cura_pct
    }
    decisiones_pais {
        SERIAL id PK
        INT partida_id FK
        INT dia
        VARCHAR tipo_medida
        VARCHAR objetivo
        TEXT motivo
        TEXT noticia
        TIMESTAMP creado_en
    }
    historial_pais_dia {
        INT partida_id PK,FK
        INT dia PK
        BOOLEAN detectada
        VARCHAR nivel_alerta
        NUMERIC cura_pct
        NUMERIC presion_social
    }
```

Las 7 tablas se crean con `backend/scripts/crear_tablas.sql` (`python -m scripts.crear_tablas`). `decisiones_pais` e `historial_pais_dia` son del rol 3; se crean en el mismo script porque tienen FK a `partidas`.

### Tablas

**`jugadores`**: quién juega; se identifica solo por su nombre.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `SERIAL` | PK |
| `nombre` | `TEXT` | `UNIQUE`, `NOT NULL` |
| `creado_en` | `TIMESTAMP` | `DEFAULT now()` |

**`partidas`**: una fila por juego, con su estado y el día en que va.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `SERIAL` | PK |
| `jugador_id` | `INT` | `NOT NULL`, FK → `jugadores(id)` |
| `estado` | `TEXT` | `NOT NULL`, `CHECK` en `activa`, `pausada`, `ganada`, `perdida` |
| `dia_actual` | `INT` | `NOT NULL`, `DEFAULT 0` |
| `ciudad_inicial` | `TEXT` | `NOT NULL` (nombre con tildes, igual que en Neo4j) |
| `creado_en` | `TIMESTAMP` | `DEFAULT now()` |
| `terminada_en` | `TIMESTAMP` | nulo mientras se juega |

**`enfermedades`**: la enfermedad de cada partida (nombre y agente). Atributos y mutaciones viven en Neo4j.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `SERIAL` | PK |
| `partida_id` | `INT` | `NOT NULL`, `UNIQUE`, FK → `partidas(id)` |
| `nombre` | `TEXT` | `NOT NULL` |
| `agente` | `TEXT` | `NOT NULL`, `CHECK` en `virus`, `bacteria`, `hongo`, `parasito` |

**`historial_ciudad_dia`**: sanos, infectados y muertos de cada ciudad al cerrar cada día.

| Columna | Tipo | Restricciones |
|---|---|---|
| `partida_id` | `INT` | `NOT NULL`, FK → `partidas(id)` |
| `dia` | `INT` | `NOT NULL` |
| `ciudad` | `TEXT` | `NOT NULL` |
| `sanos`, `infectados`, `muertos` | `INT` | `NOT NULL` |
| | | PK `(partida_id, dia, ciudad)` |

**`historial_partida_dia`**: puntos y avance de la cura al cerrar cada día.

| Columna | Tipo | Restricciones |
|---|---|---|
| `partida_id` | `INT` | `NOT NULL`, FK → `partidas(id)` |
| `dia` | `INT` | `NOT NULL` |
| `puntos_ganados`, `puntos_disponibles` | `INT` | `NOT NULL` |
| `cura_pct` | `NUMERIC(5,2)` | `NOT NULL` |
| | | PK `(partida_id, dia)` |

**`decisiones_pais`** (rol 3): cada medida, cierre o noticia del país. `id SERIAL` PK, `partida_id` FK, `dia`, `tipo_medida`, `objetivo`, `motivo`, `noticia`, `creado_en`.

**`historial_pais_dia`** (rol 3): alerta, cura y presión social por día. PK `(partida_id, dia)`, `partida_id` FK.

### Decisiones y justificación

| Decisión | Por qué |
|---|---|
| `agente` solo en `enfermedades`, no en `partidas` | Es una propiedad de la enfermedad, igual que en Neo4j `(:Enfermedad)-[:ES_DE_TIPO]->(:TipoAgente)`. Guardarlo en las dos tablas permitiría que se desincronicen. El ranking hace `JOIN` partidas–enfermedades. |
| Id de la enfermedad en Neo4j = `str(partida_id)` | Un solo id para PostgreSQL y Neo4j. |
| PK compuestas en los historiales | Una fila por partida, día (y ciudad). La propia base impide guardar dos veces el mismo día. |
| `INSERT ... ON CONFLICT ... DO UPDATE` | Si un día se guarda dos veces (reintento o prueba), se reemplaza en vez de fallar o duplicar. |
| `estado` y `agente` como `TEXT` con `CHECK` | Se leen directo en Adminer y la base rechaza valores inválidos. |
| `ciudad` como texto, sin FK | Las ciudades viven en Neo4j; copiarlas a PostgreSQL solo para la FK duplicaría el mapa. |

**Atomicidad (la "A" de ACID).** Dos operaciones escriben varias filas y deben quedar completas o no quedar:

1. **Crear partida + enfermedad** (`crear_partida_y_enfermedad`): los dos `INSERT` van dentro de `conexion_pg.transaction()`. Si el segundo falla, PostgreSQL deshace el primero y no queda una partida sin enfermedad.
2. **Guardar historial del día + `dia_actual`** (`guardar_historial_partida`): el `INSERT` del historial y el `UPDATE partidas SET dia_actual` van en la misma transacción, para que el día guardado y el día de la partida no queden distintos.

**Estado en memoria y reinicio.** Sanos, infectados y muertos de cada ciudad durante la partida viven en memoria, en el motor (`motor.estado`), y en PostgreSQL solo se guarda el cierre de cada día. Es más simple y rápido, y basta para una demo con una sola partida a la vez. El costo: si uvicorn se reinicia, ese estado se pierde. Por eso, al arrancar, `al_arrancar_servidor()` pasa a `perdida` toda partida `activa` o `pausada` y borra `partida:activa` de Redis. Así nunca queda una partida "en curso" que no se puede continuar.

**Una sola partida en curso.** Antes de crear una partida, el servicio revisa con un `SELECT` que no haya otra `activa` o `pausada`; si la hay, responde `409`.

---

## 2. Redis

### Claves

| Clave | Qué guarda | Tipo de valor | Expira | Se invalida cuando | Escribe / lee |
|---|---|---|---|---|---|
| `ranking:top10` | Top 10 de partidas ganadas | String (texto JSON) | 60 s | Termina cualquier partida: se borra dentro de `partidas.servicio.terminar()` | Escribe y lee `obtener_ranking()` (`GET /partidas/ranking`) |
| `partida:activa` | Id de la partida `activa` o `pausada` | String (ej. `"7"`) | No expira | Termina la partida (`terminar()`), al arrancar el servidor, o si apunta a una partida ya terminada | Escriben `crear_partida()` y `obtener_en_curso()`; lee `obtener_en_curso()` (`GET /partidas/en-curso`) |

Comandos usados: `GET`, `SET` (con `ex=60` para el TTL, equivalente a `SET` + `EXPIRE`) y `DELETE`.

### Estrategia: cache-aside

Ejemplo con el ranking (`servicio.obtener_ranking`):

1. Buscar en Redis la clave `ranking:top10`.
2. Si está, se responde con eso (no se toca PostgreSQL).
3. Si no está (primera vez, expiró o fue invalidada), se hace la consulta en PostgreSQL (`JOIN` de 3 tablas + `ORDER BY` + `LIMIT 10`).
4. Se guarda el resultado en Redis con TTL de 60 s y se responde.

Cuando termina una partida, el ranking puede cambiar, así que `terminar()` borra la clave. La siguiente lectura vuelve al paso 3.

**`GET /partidas/en-curso`** usa el mismo patrón con `partida:activa`: si la clave existe, se carga esa partida; si no, se busca en PostgreSQL la partida `activa` o `pausada` y se vuelve a guardar la clave. **Dato viejo:** si la clave apunta a una partida que ya terminó o no existe, se borra la clave y se responde `404`.

### Por qué estas consultas

| Consulta | Frecuente | Costosa | Cambia poco |
|---|---|---|---|
| Ranking | La pantalla de ranking se abre muchas veces | `JOIN` de 3 tablas, orden y límite; crece con las partidas | Solo cambia cuando termina una partida |
| Partida en curso | El menú la pide cada vez que se abre ("Continuar partida") | Búsqueda por estado en `partidas` | Solo cambia al crear o terminar una partida |

No se cachea el historial por día ni el estado del motor: el historial se escribe cada día (se invalidaría siempre) y el estado del motor ya está en memoria.

### Resultados medidos

Con `python -m scripts.demo_cache [N]`: N partidas ganadas de prueba, 50 lecturas del ranking desde cada base.

| Partidas | PostgreSQL (promedio) | Redis (promedio) | Redis más rápido |
|---|---|---|---|
| 30 | 0,313 ms | 0,201 ms | 1,6 veces |
| 20.000 | 5,574 ms | 0,232 ms | 24,1 veces |

**Conclusión.** Con pocos datos casi no hay diferencia: PostgreSQL resuelve la consulta en memoria y la mayor parte del tiempo es la ida y vuelta por la red, que Redis también paga. El valor de la caché crece con el volumen: el tiempo de Redis no cambia, el de PostgreSQL crece con las filas. Además, cada lectura desde Redis es una consulta menos para PostgreSQL. La demo también comprueba el TTL (60 s) y que terminar una partida borra la clave.

Nota: tras la carga masiva de la demo se ejecuta `ANALYZE`; sin estadísticas actualizadas, la primera consulta llegó a tardar 8 s y falseaba el promedio.

---

## 3. Comunicación con el resto del sistema

Regla del proyecto: un módulo llama al **servicio** de otro, nunca a su repositorio.

### Funciones de `partidas.servicio` que usan otros módulos

| Función | Quién la llama | Qué hace |
|---|---|---|
| `guardar_dia(partida_id, dia, ciudades, puntos_ganados, puntos_disponibles, cura_pct)` | Motor, al cerrar cada día | Guarda los dos historiales y `dia_actual`. `ciudades` = lista de `{nombre, sanos, infectados, muertos}` |
| `terminar(partida_id, resultado)` | Motor (sanos ≤ 5 % de la población inicial → `ganada`; cura = 100 % → `perdida`) y `POST /partidas/{id}/terminar` | Cambia el estado, guarda `terminada_en` y borra `ranking:top10` y `partida:activa` |
| `esta_activa(partida_id) -> bool` | Motor, en `/contagio/avanzar-dia` | `True` solo si la partida existe y está `activa` |

### Lo que llama partidas

| Llamada | Módulo | Para qué |
|---|---|---|
| `mutaciones_servicio.crear_enfermedad(str(partida_id), nombre, agente)` | Mutaciones (rol 2) | Crea el nodo `:Enfermedad` en Neo4j con 0 puntos y lo une a su `:TipoAgente`. Si el árbol no está cargado lanza `AgenteNoCargado` (`RuntimeError`); partidas lo convierte en `ValueError` y el router responde `409` |
| `pais_servicio.reiniciar_pais()` | País (rol 3) | Rutas abiertas en Neo4j, estado del país limpio y caché del mapa borrada |
| `contagio_servicio.iniciar_partida(partida_id, agente, ciudad_inicial)` | Contagio (rol 1) | Arranca el motor en memoria con el paciente cero |

**Riesgo del `MERGE` en Neo4j.** `crear_enfermedad` usa `MERGE (:Enfermedad {id})` con `ON CREATE`. Si se borra PostgreSQL pero no Neo4j, los ids de `partidas` vuelven a empezar en 1 y una enfermedad nueva heredaría el nodo viejo con sus puntos y mutaciones. Solución para la demo: al resetear, resetear las dos bases.

### Crear una partida de punta a punta

```mermaid
sequenceDiagram
    participant F as Frontend
    participant R as partidas.router
    participant S as partidas.servicio
    participant PG as PostgreSQL
    participant M as mutaciones.servicio
    participant P as pais.servicio
    participant C as contagio.servicio
    participant RD as Redis

    F->>R: POST /partidas {jugador, nombre_enfermedad, agente, ciudad_inicial}
    R->>S: crear_partida(datos)
    S->>PG: SELECT partida activa o pausada
    alt ya hay una
        S-->>R: ValueError
        R-->>F: 409
    end
    S->>C: obtener_mapa() (la ciudad debe existir; si no, 409)
    S->>PG: obtener_o_crear_jugador
    S->>PG: BEGIN; INSERT partidas; INSERT enfermedades; COMMIT
    S->>M: crear_enfermedad(str(partida_id), nombre, agente)
    S->>P: reiniciar_pais()
    S->>C: iniciar_partida(partida_id, agente, ciudad_inicial)
    Note over S,C: Si alguno falla: se borran la partida, su enfermedad<br/>y el jugador si era nuevo (una transacción),<br/>se borra partida:activa y se relanza el error<br/>(AgenteNoCargado → ValueError → 409)
    S->>RD: SET partida:activa = id
    S->>PG: SELECT partida (JOIN jugadores, enfermedades)
    S-->>R: partida
    R-->>F: 201 Partida
```
