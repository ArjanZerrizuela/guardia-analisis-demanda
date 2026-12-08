"""
ETL: lee el CSV crudo, limpia y transforma, y carga el modelo estrella en SQLite
(data/dw_guardia.sqlite).
"""
from pathlib import Path
import sqlite3
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "data" / "raw" / "consultas_guardia_2025.csv"
DW = RAIZ / "data" / "dw_guardia.sqlite"

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
TIPO_COBERTURA = {"PAMI": "Obra social", "IOMA": "Obra social",
                  "Otra obra social": "Obra social", "Prepaga": "Prepaga",
                  "Particular": "Particular"}


def extraer() -> pd.DataFrame:
    return pd.read_csv(CRUDO, parse_dates=["fecha_hora_ingreso"])


def transformar(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    # Limpieza básica: duplicados, nulos y rangos válidos
    df = df.drop_duplicates("id_consulta").dropna(subset=["fecha_hora_ingreso", "servicio", "cobertura"])
    df = df[df["edad"].between(0, 110) & df["espera_min"].ge(0)].copy()

    df["id_fecha"] = df["fecha_hora_ingreso"].dt.strftime("%Y%m%d").astype(int)
    df["hora"] = df["fecha_hora_ingreso"].dt.hour
    estudios = ["estudio_laboratorio", "estudio_radiografia", "estudio_tomografia", "estudio_ecg"]
    df["cantidad_estudios"] = df[estudios].sum(axis=1)
    df["rango_etario"] = pd.cut(df["edad"], bins=[-1, 17, 39, 59, 74, 120],
                                labels=["0-17", "18-39", "40-59", "60-74", "75+"]).astype(str)

    fechas = pd.date_range(df["fecha_hora_ingreso"].min().normalize(),
                           df["fecha_hora_ingreso"].max().normalize(), freq="D")
    dim_fecha = pd.DataFrame({
        "id_fecha": fechas.strftime("%Y%m%d").astype(int),
        "fecha": fechas.strftime("%Y-%m-%d"),
        "anio": fechas.year,
        "mes": fechas.month,
        "nombre_mes": [MESES[m - 1] for m in fechas.month],
        "dia_semana": fechas.dayofweek,
        "nombre_dia": [DIAS[d] for d in fechas.dayofweek],
        "es_fin_semana": (fechas.dayofweek >= 5).astype(int),
    })
    dim_cobertura = pd.DataFrame({"cobertura": sorted(df["cobertura"].unique())})
    dim_cobertura["id_cobertura"] = range(1, len(dim_cobertura) + 1)
    dim_cobertura["tipo"] = dim_cobertura["cobertura"].map(TIPO_COBERTURA)
    dim_servicio = pd.DataFrame({"servicio": sorted(df["servicio"].unique())})
    dim_servicio["id_servicio"] = range(1, len(dim_servicio) + 1)

    fact = (df.merge(dim_cobertura[["cobertura", "id_cobertura"]], on="cobertura")
              .merge(dim_servicio, on="servicio"))
    fact = fact[["id_consulta", "id_fecha", "hora", "id_servicio", "id_cobertura", "edad",
                 "rango_etario", "triage", "espera_min", *estudios, "cantidad_estudios", "internacion"]]
    return {"dim_fecha": dim_fecha,
            "dim_cobertura": dim_cobertura[["id_cobertura", "cobertura", "tipo"]],
            "dim_servicio": dim_servicio[["id_servicio", "servicio"]],
            "fact_consulta": fact.sort_values("id_consulta")}


def cargar(tablas: dict[str, pd.DataFrame]) -> None:
    with sqlite3.connect(DW) as con:
        con.executescript((RAIZ / "sql" / "01_modelo_dw.sql").read_text(encoding="utf-8"))
        for nombre in ["dim_fecha", "dim_cobertura", "dim_servicio", "fact_consulta"]:
            tablas[nombre].to_sql(nombre, con, if_exists="append", index=False)
        for nombre in tablas:
            n = con.execute(f"SELECT COUNT(*) FROM {nombre}").fetchone()[0]
            print(f"  {nombre:<15} {n:>7,} filas")


if __name__ == "__main__":
    print("ETL -> data warehouse de guardia")
    cargar(transformar(extraer()))
