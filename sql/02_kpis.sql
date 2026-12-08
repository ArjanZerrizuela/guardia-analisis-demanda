-- Consultas de KPIs sobre el data warehouse. Cada bloque empieza con "-- name: <clave>"
-- para que src/analisis.py las ejecute por nombre.

-- name: resumen_general
SELECT COUNT(*)                                   AS consultas,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT id_fecha), 1) AS promedio_diario,
       SUM(internacion)                           AS internaciones,
       ROUND(100.0 * AVG(internacion), 1)         AS tasa_internacion_pct,
       ROUND(AVG(espera_min), 1)                  AS espera_promedio_min,
       ROUND(100.0 * AVG(cantidad_estudios > 0), 1) AS pct_con_estudios
FROM fact_consulta;

-- name: consultas_por_mes
SELECT f.mes, f.nombre_mes,
       COUNT(*)                                   AS consultas,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT c.id_fecha), 1) AS promedio_diario,
       SUM(c.internacion)                         AS internaciones
FROM fact_consulta c JOIN dim_fecha f USING (id_fecha)
GROUP BY f.mes, f.nombre_mes
ORDER BY f.mes;

-- name: demanda_dia_hora
SELECT f.dia_semana, f.nombre_dia, c.hora,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT c.id_fecha), 2) AS promedio_consultas
FROM fact_consulta c JOIN dim_fecha f USING (id_fecha)
GROUP BY f.dia_semana, f.nombre_dia, c.hora
ORDER BY f.dia_semana, c.hora;

-- name: espera_por_hora
SELECT hora,
       ROUND(AVG(espera_min), 1) AS espera_promedio_min,
       COUNT(*)                  AS consultas
FROM fact_consulta
GROUP BY hora
ORDER BY hora;

-- name: estudios_por_servicio
SELECT s.servicio,
       COUNT(*)                                         AS consultas,
       ROUND(100.0 * AVG(c.estudio_laboratorio), 1)     AS pct_laboratorio,
       ROUND(100.0 * AVG(c.estudio_radiografia), 1)     AS pct_radiografia,
       ROUND(100.0 * AVG(c.estudio_tomografia), 1)      AS pct_tomografia,
       ROUND(100.0 * AVG(c.estudio_ecg), 1)             AS pct_ecg
FROM fact_consulta c JOIN dim_servicio s USING (id_servicio)
GROUP BY s.servicio;

-- name: internacion_por_cobertura
SELECT cb.cobertura,
       COUNT(*)                               AS consultas,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_consulta), 1) AS participacion_pct,
       ROUND(100.0 * AVG(c.internacion), 1)   AS tasa_internacion_pct
FROM fact_consulta c JOIN dim_cobertura cb USING (id_cobertura)
GROUP BY cb.cobertura
ORDER BY consultas DESC;

-- name: internacion_por_edad
SELECT rango_etario,
       COUNT(*)                             AS consultas,
       ROUND(100.0 * AVG(internacion), 1)   AS tasa_internacion_pct
FROM fact_consulta
GROUP BY rango_etario
ORDER BY MIN(edad);
