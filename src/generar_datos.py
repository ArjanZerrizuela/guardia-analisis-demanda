"""
Genera un dataset SIMULADO de consultas de guardia de un sanatorio (año 2025).

No contiene datos reales de pacientes: los volúmenes y patrones se inspiran en la
operación habitual de una guardia (≈75 consultas por día, mayor demanda en invierno,
picos a la mañana y a la tarde-noche) y se generan con una semilla fija para que el
resultado sea reproducible.
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "data" / "raw"
SALIDA.mkdir(parents=True, exist_ok=True)

fechas = pd.date_range("2025-01-01", "2025-12-31", freq="D")

# Estacionalidad mensual (invierno con más consultas respiratorias)
factor_mes = {1: 0.90, 2: 0.88, 3: 0.95, 4: 1.00, 5: 1.10, 6: 1.22,
              7: 1.28, 8: 1.18, 9: 1.02, 10: 0.97, 11: 0.93, 12: 0.95}
# Día de la semana: lunes más cargado, domingo más tranquilo
factor_dia = {0: 1.15, 1: 1.05, 2: 1.00, 3: 1.00, 4: 1.02, 5: 0.92, 6: 0.86}
# Distribución horaria de llegadas (24 h)
peso_hora = np.array([2, 1.5, 1, 1, 1, 1.5, 3, 5, 7, 8, 8, 7,
                      6, 6, 6, 6, 6.5, 7, 7.5, 7, 6, 5, 4, 3], dtype=float)
peso_hora /= peso_hora.sum()

coberturas = ["PAMI", "IOMA", "Prepaga", "Otra obra social", "Particular"]
p_cobertura = [0.38, 0.14, 0.22, 0.20, 0.06]

filas = []
id_consulta = 1
for fecha in fechas:
    media = 75 * factor_mes[fecha.month] * factor_dia[fecha.dayofweek]
    n = rng.poisson(media)
    horas = rng.choice(24, size=n, p=peso_hora)
    for h in horas:
        servicio = rng.choice(["Guardia clínica", "Traumatología"], p=[0.68, 0.32])
        cobertura = rng.choice(coberturas, p=p_cobertura)
        edad = int(np.clip(rng.normal(52 if cobertura == "PAMI" else 38, 18), 1, 98))
        if cobertura == "PAMI":
            edad = max(edad, 60)
        # Estudios solicitados según servicio
        if servicio == "Traumatología":
            rx = rng.random() < 0.85
            tc = rng.random() < 0.18
            lab = rng.random() < 0.20
            ecg = rng.random() < 0.05
        else:
            rx = rng.random() < 0.45
            tc = rng.random() < 0.15
            lab = rng.random() < 0.70
            ecg = rng.random() < (0.45 if edad >= 60 else 0.15)
        # Triage (1 = más urgente)
        triage = int(rng.choice([1, 2, 3, 4, 5], p=[0.02, 0.10, 0.38, 0.40, 0.10]))
        # Probabilidad de internación según edad, triage y servicio
        p_int = 0.04 + 0.10 * (edad >= 70) + 0.25 * (triage <= 2) + 0.04 * (servicio == "Guardia clínica")
        internado = rng.random() < min(p_int, 0.9)
        # Espera en minutos: crece en horas pico y baja con triage urgente
        base_espera = 20 + 25 * peso_hora[h] / peso_hora.max() * factor_mes[fecha.month]
        espera = max(0, rng.gamma(2.0, base_espera / 2.0) * (0.3 if triage <= 2 else 1.0))
        minuto = int(rng.integers(0, 60))
        filas.append({
            "id_consulta": id_consulta,
            "fecha_hora_ingreso": fecha + pd.Timedelta(hours=int(h), minutes=minuto),
            "servicio": servicio,
            "cobertura": cobertura,
            "edad": edad,
            "triage": triage,
            "espera_min": round(espera, 1),
            "estudio_laboratorio": int(lab),
            "estudio_radiografia": int(rx),
            "estudio_tomografia": int(tc),
            "estudio_ecg": int(ecg),
            "internacion": int(internado),
        })
        id_consulta += 1

df = pd.DataFrame(filas).sort_values("fecha_hora_ingreso").reset_index(drop=True)
df["id_consulta"] = range(1, len(df) + 1)
df.to_csv(SALIDA / "consultas_guardia_2025.csv", index=False)
print(f"Generadas {len(df):,} consultas -> {SALIDA / 'consultas_guardia_2025.csv'}")
