-- Modelo dimensional (esquema estrella) del mini data warehouse de guardia.
-- Motor: SQLite. Grano de la tabla de hechos: una consulta de guardia.

DROP TABLE IF EXISTS fact_consulta;
DROP TABLE IF EXISTS dim_fecha;
DROP TABLE IF EXISTS dim_cobertura;
DROP TABLE IF EXISTS dim_servicio;

CREATE TABLE dim_fecha (
    id_fecha      INTEGER PRIMARY KEY,   -- AAAAMMDD
    fecha         TEXT NOT NULL,
    anio          INTEGER,
    mes           INTEGER,
    nombre_mes    TEXT,
    dia_semana    INTEGER,               -- 0 = lunes
    nombre_dia    TEXT,
    es_fin_semana INTEGER
);

CREATE TABLE dim_cobertura (
    id_cobertura INTEGER PRIMARY KEY,
    cobertura    TEXT UNIQUE NOT NULL,
    tipo         TEXT                    -- Obra social / Prepaga / Particular
);

CREATE TABLE dim_servicio (
    id_servicio INTEGER PRIMARY KEY,
    servicio    TEXT UNIQUE NOT NULL
);

CREATE TABLE fact_consulta (
    id_consulta         INTEGER PRIMARY KEY,
    id_fecha            INTEGER REFERENCES dim_fecha(id_fecha),
    hora                INTEGER,
    id_servicio         INTEGER REFERENCES dim_servicio(id_servicio),
    id_cobertura        INTEGER REFERENCES dim_cobertura(id_cobertura),
    edad                INTEGER,
    rango_etario        TEXT,
    triage              INTEGER,
    espera_min          REAL,
    estudio_laboratorio INTEGER,
    estudio_radiografia INTEGER,
    estudio_tomografia  INTEGER,
    estudio_ecg         INTEGER,
    cantidad_estudios   INTEGER,
    internacion         INTEGER
);

CREATE INDEX ix_fact_fecha ON fact_consulta(id_fecha);
CREATE INDEX ix_fact_cobertura ON fact_consulta(id_cobertura);
