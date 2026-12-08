# Análisis de demanda de una guardia médica

Proyecto de análisis de datos aplicado a la gestión de una guardia de sanatorio: **cuánta gente llega, cuándo, qué estudios se piden y quiénes terminan internados**, para ayudar a planificar personal administrativo, turnos y recursos.

> **Datos simulados.** El dataset se genera con `src/generar_datos.py` (semilla fija, reproducible). No contiene datos reales de pacientes. Los volúmenes y circuitos (≈75–80 consultas por día, guardia clínica y traumatología, laboratorio, radiografía, tomografía y ECG, coberturas PAMI, IOMA y prepagas) se inspiran en mi experiencia como administrativo de guardia e internación.

## Herramientas
Python (Pandas, NumPy, Matplotlib) · SQL (SQLite) · modelado dimensional (esquema estrella) · exportación lista para Power BI

## Qué hace
1. **Genera** un año de consultas de guardia (`data/raw/consultas_guardia_2025.csv`, ~28.000 filas).
2. **ETL** (`src/etl.py`): limpia, crea columnas derivadas (hora, rango etario, cantidad de estudios) y carga un **mini data warehouse** en SQLite con esquema estrella:
   - `fact_consulta` (una fila por consulta)
   - `dim_fecha`, `dim_cobertura`, `dim_servicio`
3. **Análisis** (`src/analisis.py`): ejecuta los KPIs escritos en SQL (`sql/02_kpis.sql`), genera los gráficos de `img/` y exporta las tablas del modelo en `data/powerbi/` para armar un tablero en Power BI.

## Resultados principales

| Indicador | Valor |
|---|---|
| Consultas en el año | 28.406 |
| Promedio de consultas por día | 77,8 |
| Internaciones | 2.923 (10,3 %) |
| Espera promedio | 36 min |
| Consultas con al menos un estudio | 90,2 % |

**1. El invierno concentra la demanda.** Julio llega a 97 consultas por día, un 25 % más que el promedio anual y casi un 50 % más que febrero.

![Consultas por mes](img/01_consultas_por_mes.png)

**2. Dos picos diarios: 8–11 h y 17–19 h.** Los lunes a la mañana son el momento más cargado de la semana.

![Mapa de calor](img/02_mapa_calor_dia_hora.png)

**3. La espera acompaña a la demanda.** En las horas pico la espera promedio supera los 40 minutos, contra unos 22 minutos de madrugada.

![Espera por hora](img/03_espera_por_hora.png)

**4. Cada servicio pide estudios distintos.** En guardia clínica predomina el laboratorio (70 %); en traumatología, la radiografía (85 %). Esto define qué autorizaciones va a tener que gestionar admisión en cada caso.

![Estudios por servicio](img/04_estudios_por_servicio.png)

**5. La internación se duplica en mayores de 75 años** (18,7 % frente a ~10 % en el resto).

![Internación por edad](img/05_internacion_por_edad.png)

## Recomendaciones de gestión
- **Reforzar admisión de 8 a 11 h y de 17 a 19 h**, sobre todo los lunes, y entre junio y agosto.
- **Anticipar autorizaciones**: laboratorio en guardia clínica y radiografía en traumatología son los estudios más frecuentes; tener los circuitos de autorización listos reduce demoras.
- **Prever camas en invierno**: más consultas y más pacientes mayores implican más internaciones.

## Cómo ejecutarlo
```bash
pip install -r requirements.txt
python src/generar_datos.py   # crea el CSV simulado
python src/etl.py             # arma el data warehouse en SQLite
python src/analisis.py        # KPIs, gráficos y CSV para Power BI
```

## Estructura
```
├── data/
│   ├── raw/consultas_guardia_2025.csv   # datos simulados
│   ├── powerbi/                          # tablas del modelo para Power BI
│   └── resumen_kpis.md
├── img/                                  # gráficos generados
├── sql/
│   ├── 01_modelo_dw.sql                  # esquema estrella
│   └── 02_kpis.sql                       # consultas de KPIs
└── src/
    ├── generar_datos.py
    ├── etl.py
    └── analisis.py
```

---
Autor: **Arian Zerrizuela** · Administrativo de salud y analista de datos
