"""
Ejecuta los KPIs de sql/02_kpis.sql sobre el data warehouse, genera los gráficos
en img/ y exporta tablas listas para Power BI en data/powerbi/.
"""
from pathlib import Path
import re
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DW = RAIZ / "data" / "dw_guardia.sqlite"
IMG = RAIZ / "img"
PBI = RAIZ / "data" / "powerbi"
IMG.mkdir(exist_ok=True)
PBI.mkdir(parents=True, exist_ok=True)

AZUL, CELESTE, GRIS = "#1F3A5F", "#4F86C6", "#8A8F98"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "figure.dpi": 120})


def cargar_consultas() -> dict[str, str]:
    texto = (RAIZ / "sql" / "02_kpis.sql").read_text(encoding="utf-8")
    bloques = re.split(r"^-- name: (\w+)\s*$", texto, flags=re.M)[1:]
    return {bloques[i]: bloques[i + 1].strip() for i in range(0, len(bloques), 2)}


def main() -> None:
    consultas = cargar_consultas()
    with sqlite3.connect(DW) as con:
        r = {k: pd.read_sql(q, con) for k, q in consultas.items()}
        # Tablas del modelo para conectar Power BI
        for t in ["dim_fecha", "dim_cobertura", "dim_servicio", "fact_consulta"]:
            pd.read_sql(f"SELECT * FROM {t}", con).to_csv(PBI / f"{t}.csv", index=False)

    g = r["resumen_general"].iloc[0]
    print("Resumen general\n", r["resumen_general"].to_string(index=False), "\n")

    # 1) Promedio diario por mes
    m = r["consultas_por_mes"]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(m["nombre_mes"].str[:3], m["promedio_diario"], color=CELESTE)
    pico = m.loc[m["promedio_diario"].idxmax()]
    ax.axhline(g["promedio_diario"], color=GRIS, ls="--", lw=1)
    ax.text(11.4, g["promedio_diario"] + 1, f"Promedio anual {g['promedio_diario']:.0f}", ha="right", color=GRIS)
    ax.set_title(f"Consultas diarias promedio por mes (pico en {pico['nombre_mes']})")
    ax.set_ylabel("Consultas por día")
    fig.tight_layout(); fig.savefig(IMG / "01_consultas_por_mes.png"); plt.close(fig)

    # 2) Mapa de calor día x hora
    dh = r["demanda_dia_hora"].pivot(index="nombre_dia", columns="hora", values="promedio_consultas")
    orden = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    dh = dh.reindex(orden)
    fig, ax = plt.subplots(figsize=(11, 3.6))
    im = ax.imshow(dh.values, aspect="auto", cmap="Blues")
    ax.set_xticks(range(24), [f"{h:02d}" for h in range(24)])
    ax.set_yticks(range(7), dh.index)
    ax.set_xlabel("Hora de ingreso")
    ax.set_title("Demanda promedio por día y hora (consultas por hora)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout(); fig.savefig(IMG / "02_mapa_calor_dia_hora.png"); plt.close(fig)

    # 3) Espera promedio por hora vs volumen
    e = r["espera_por_hora"]
    fig, ax1 = plt.subplots(figsize=(9, 4))
    ax1.bar(e["hora"], e["consultas"], color="#D6E2F0", label="Consultas (año)")
    ax1.set_xlabel("Hora de ingreso"); ax1.set_ylabel("Consultas en el año")
    ax2 = ax1.twinx()
    ax2.plot(e["hora"], e["espera_promedio_min"], color=AZUL, marker="o", lw=2, label="Espera promedio")
    ax2.set_ylabel("Minutos de espera"); ax2.spines["right"].set_visible(True)
    ax1.set_title("La espera sube en las horas de más demanda")
    fig.tight_layout(); fig.savefig(IMG / "03_espera_por_hora.png"); plt.close(fig)

    # 4) Estudios por servicio
    s = r["estudios_por_servicio"].set_index("servicio")[["pct_laboratorio", "pct_radiografia", "pct_tomografia", "pct_ecg"]]
    s.columns = ["Laboratorio", "Radiografía", "Tomografía", "ECG"]
    fig, ax = plt.subplots(figsize=(9, 4))
    s.T.plot(kind="bar", ax=ax, color=[AZUL, CELESTE], rot=0)
    ax.set_ylabel("% de consultas con el estudio")
    ax.set_title("Estudios solicitados por servicio")
    ax.legend(title="")
    fig.tight_layout(); fig.savefig(IMG / "04_estudios_por_servicio.png"); plt.close(fig)

    # 5) Internación por rango etario
    ie = r["internacion_por_edad"]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.bar(ie["rango_etario"], ie["tasa_internacion_pct"], color=AZUL)
    for x, y in zip(ie["rango_etario"], ie["tasa_internacion_pct"]):
        ax.text(x, y + 0.4, f"{y:.1f}%", ha="center")
    ax.set_ylabel("% de consultas que se internan")
    ax.set_xlabel("Rango etario")
    ax.set_title("Tasa de internación por edad")
    fig.tight_layout(); fig.savefig(IMG / "05_internacion_por_edad.png"); plt.close(fig)

    # Resumen en markdown para el README
    lineas = ["| Indicador | Valor |", "|---|---|",
              f"| Consultas en el año | {int(g['consultas']):,} |".replace(",", "."),
              f"| Promedio de consultas por día | {g['promedio_diario']:.1f} |",
              f"| Internaciones | {int(g['internaciones']):,} ({g['tasa_internacion_pct']:.1f} %) |".replace(",", "."),
              f"| Espera promedio | {g['espera_promedio_min']:.0f} min |",
              f"| Consultas con al menos un estudio | {g['pct_con_estudios']:.1f} % |"]
    (RAIZ / "data" / "resumen_kpis.md").write_text("\n".join(lineas) + "\n\n"
        + r["internacion_por_cobertura"].to_markdown(index=False) + "\n", encoding="utf-8")
    for k in ["consultas_por_mes", "estudios_por_servicio", "internacion_por_cobertura", "internacion_por_edad"]:
        print(k, "\n", r[k].to_string(index=False), "\n")
    print(r["espera_por_hora"].to_string(index=False))


if __name__ == "__main__":
    main()
