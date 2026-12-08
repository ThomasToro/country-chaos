-- Tablas de PostgreSQL de Country Chaos (CONTRATO.md, secciones 6 y 5.9).
-- Se puede correr varias veces: CREATE TABLE IF NOT EXISTS no falla si la tabla ya existe.


-- Jugadores: se identifican solo por su nombre
CREATE TABLE IF NOT EXISTS jugadores (
    id         SERIAL PRIMARY KEY,
    nombre     TEXT UNIQUE NOT NULL,
    creado_en  TIMESTAMP DEFAULT now()
);

-- Partidas: una por juego, con su estado y el día en que va
CREATE TABLE IF NOT EXISTS partidas (
    id              SERIAL PRIMARY KEY,
    jugador_id      INT NOT NULL REFERENCES jugadores(id),
    estado          TEXT NOT NULL CHECK (estado IN ('activa', 'pausada', 'ganada', 'perdida')),
    dia_actual      INT NOT NULL DEFAULT 0,
    ciudad_inicial  TEXT NOT NULL,
    creado_en       TIMESTAMP DEFAULT now(),
    terminada_en    TIMESTAMP NULL
);

-- Enfermedades: una por partida; atributos y mutaciones viven en Neo4j
CREATE TABLE IF NOT EXISTS enfermedades (
    id          SERIAL PRIMARY KEY,
    partida_id  INT NOT NULL UNIQUE REFERENCES partidas(id),
    nombre      TEXT NOT NULL,
    agente      TEXT NOT NULL CHECK (agente IN ('virus', 'bacteria', 'hongo', 'parasito'))
);

-- Historial por ciudad: sanos, infectados y muertos de cada ciudad al cerrar cada día
CREATE TABLE IF NOT EXISTS historial_ciudad_dia (
    partida_id  INT NOT NULL REFERENCES partidas(id),
    dia         INT NOT NULL,
    ciudad      TEXT NOT NULL,
    sanos       INT NOT NULL,
    infectados  INT NOT NULL,
    muertos     INT NOT NULL,
    PRIMARY KEY (partida_id, dia, ciudad)
);

-- Historial de la partida: puntos y avance de la cura al cerrar cada día
CREATE TABLE IF NOT EXISTS historial_partida_dia (
    partida_id          INT NOT NULL REFERENCES partidas(id),
    dia                 INT NOT NULL,
    puntos_ganados      INT NOT NULL,
    puntos_disponibles  INT NOT NULL,
    cura_pct            NUMERIC(5,2) NOT NULL,
    PRIMARY KEY (partida_id, dia)
);


-- Definidas por rol 3 (sección 5.9); se crean aquí porque tienen FK a partidas

-- Decisiones del país: cada medida, cierre o noticia que toma el país en un día
CREATE TABLE IF NOT EXISTS decisiones_pais (
    id           SERIAL PRIMARY KEY,
    partida_id   INT REFERENCES partidas(id),
    dia          INT,
    tipo_medida  VARCHAR(40),
    objetivo     VARCHAR(120),
    motivo       TEXT,
    noticia      TEXT,
    creado_en    TIMESTAMP DEFAULT NOW()
);

-- Historial del país: alerta, cura y presión social al cerrar cada día
CREATE TABLE IF NOT EXISTS historial_pais_dia (
    partida_id      INT REFERENCES partidas(id),
    dia             INT,
    detectada       BOOLEAN,
    nivel_alerta    VARCHAR(30),
    cura_pct        NUMERIC(5,2),
    presion_social  NUMERIC(5,2),
    PRIMARY KEY (partida_id, dia)
);
