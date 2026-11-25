import pandas as pd
import numpy as np


def cargar_y_procesar_csv(archivo_csv) -> pd.DataFrame:
    df = pd.read_csv(archivo_csv)

    # Tiempo relativo desde el inicio de la sesión
    df["Tiempo_Segundos"] = (df["TimestampMS"] - df["TimestampMS"].iloc[0]) / 1000.0

    # Si el CSV no trae la columna Vuelta (versiones anteriores), usamos meta virtual
    if "Vuelta" not in df.columns:
        meta_x, meta_z = df["PositionX"].iloc[0], df["PositionZ"].iloc[0]
        dist_meta = np.sqrt((df["PositionX"] - meta_x) ** 2 + (df["PositionZ"] - meta_z) ** 2)
        vueltas = []
        vuelta_actual = 1
        ultimo_cruce = 0.0
        for d, t in zip(dist_meta, df["Tiempo_Segundos"]):
            if d < 15.0 and (t - ultimo_cruce) > 30.0:
                vuelta_actual += 1
                ultimo_cruce = t
            vueltas.append(vuelta_actual)
        df["Vuelta"] = vueltas

    # Distancia recorrida dentro de cada vuelta (clave para alinear curvas)
    if "Distancia_Total_m" in df.columns and df["Distancia_Total_m"].max() > 0:
        df["Distancia_Vuelta_m"] = df.groupby("Vuelta")["Distancia_Total_m"].transform(
            lambda x: x - x.iloc[0]
        )
    else:
        # Cálculo geométrico por Teorema de Pitágoras como respaldo
        dx = df.groupby("Vuelta")["PositionX"].diff().fillna(0)
        dz = df.groupby("Vuelta")["PositionZ"].diff().fillna(0)
        df["Distancia_Vuelta_m"] = np.sqrt(dx ** 2 + dz ** 2).groupby(df["Vuelta"]).cumsum()

    # Desgaste máximo entre las 4 llantas (útil para estrategia)
    cols_desgaste = ["Desgaste_FL", "Desgaste_FR", "Desgaste_RL", "Desgaste_RR"]
    if all(c in df.columns for c in cols_desgaste):
        df["Desgaste_Max_pct"] = df[cols_desgaste].max(axis=1)

    return df


def calcular_kpis_vuelta(df_vuelta: pd.DataFrame) -> dict:
    total = len(df_vuelta)
    if total == 0:
        return {}

    coasting = ((df_vuelta["Acelerador_pct"] < 2.0) & (df_vuelta["Freno_pct"] < 2.0)).sum()
    overlap = ((df_vuelta["Acelerador_pct"] > 5.0) & (df_vuelta["Freno_pct"] > 5.0)).sum()

    kpis = {
        "vel_max": df_vuelta["Velocidad_kmh"].max(),
        "duracion_seg": df_vuelta["Tiempo_Segundos"].iloc[-1] - df_vuelta["Tiempo_Segundos"].iloc[0],
        "coasting_pct": (coasting / total) * 100.0,
        "overlap_pct": (overlap / total) * 100.0,
        "rpm_max": df_vuelta["RPM_Actual"].max() if "RPM_Actual" in df_vuelta.columns else 0.0,
        "perdida_agarre_pct": (
            ((df_vuelta["Slip_Max"] > 1.0).sum() / total) * 100.0
            if "Slip_Max" in df_vuelta.columns else None
        ),
    }
    return kpis