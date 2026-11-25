import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score


def _entrenar_y_graficar(resumen_df, col_y, nombre_metrica, umbral_critico, es_decreciente=True):
    """
    Entrena una Regresión Lineal Simple: y = m*x + b
    x = Número de vuelta, y = Métrica (Combustible o Desgaste)
    """
    X = resumen_df[["Vuelta"]].values
    y = resumen_df[col_y].values

    modelo = LinearRegression()
    modelo.fit(X, y)

    pendiente = modelo.coef_[0]
    intercepto = modelo.intercept_
    y_pred_hist = modelo.predict(X)
    r2 = r2_score(y, y_pred_hist) if len(y) > 2 else 1.0

    # Validar si realmente hay consumo o desgaste activo en el juego
    if (es_decreciente and pendiente >= -0.01) or (not es_decreciente and pendiente <= 0.01):
        st.info(
            f"No se detecta variación significativa en **{nombre_metrica}** "
            f"(pendiente = `{pendiente:.4f}` por vuelta). Verifica tener activado el desgaste "
            "en las reglas de Forza y haber completado al menos 2 vueltas."
        )
        return None

    # Despejamos x en: umbral_critico = m * x + b  =>  x = (umbral - b) / m
    vuelta_critica = (umbral_critico - intercepto) / pendiente
    vuelta_pit_recomendada = max(int(np.floor(vuelta_critica)), int(resumen_df["Vuelta"].max()))

    # Proyección futura para la gráfica
    x_futuro = np.arange(resumen_df["Vuelta"].min(), max(vuelta_critica + 2, resumen_df["Vuelta"].max() + 3), 1)
    y_futuro = modelo.predict(x_futuro.reshape(-1, 1))

    fig = go.Figure()

    # Puntos reales capturados
    fig.add_trace(go.Scatter(
        x=resumen_df["Vuelta"], y=y,
        mode="markers", name="Datos Reales",
        marker=dict(size=10, color="#00d2ff")
    ))

    # Recta de regresión proyectada
    fig.add_trace(go.Scatter(
        x=x_futuro, y=y_futuro,
        mode="lines", name=f"Regresión (m = {pendiente:.2f}%/vuelta)",
        line=dict(color="#ffa500", dash="dash", width=2.5)
    ))

    # Línea de umbral crítico
    fig.add_hline(
        y=umbral_critico, line_color="red", line_dash="dot",
        annotation_text=f"Límite crítico ({umbral_critico}%)"
    )

    # Marca vertical de la vuelta predicha
    fig.add_vline(
        x=vuelta_critica, line_color="#ff4b4b", line_width=2,
        annotation_text=f"Límite en Vuelta {vuelta_critica:.1f}"
    )

    fig.update_layout(
        title=f"Predicción Lineal: {nombre_metrica}",
        xaxis_title="Número de Vuelta (x)",
        yaxis_title=f"{nombre_metrica} (y)",
        yaxis_range=[0, 105],
        height=400
    )

    st.plotly_chart(fig, use_container_width=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Tasa por vuelta (m)", f"{pendiente:+.2f} %")
    c2.metric("Ajuste del modelo (R²)", f"{r2:.3f}")
    c3.metric("Entrar a Pits en Vuelta", f"Vuelta {vuelta_pit_recomendada}")

    return vuelta_pit_recomendada


def render_estrategia_ml(df: pd.DataFrame):
    st.subheader("🤖 Estrategia de Carrera con Regresión Lineal Simple")
    st.markdown(
        "Agrupamos el estado final de cada vuelta para entrenar un modelo $y = mx + b$ "
        "que predice tu ventana óptima de parada en boxes (**Pit Stop**)."
    )

    # Agrupamos por vuelta tomando el valor final registrado en cada una
    agg_dict = {}
    if "Combustible_pct" in df.columns:
        agg_dict["Combustible_pct"] = "last"
    if "Desgaste_Max_pct" in df.columns:
        agg_dict["Desgaste_Max_pct"] = "max"

    if not agg_dict:
        st.warning("Tu CSV actual no incluye datos de combustible ni desgaste de llantas.")
        return

    resumen = df.groupby("Vuelta", as_index=False).agg(agg_dict)

    if len(resumen) < 2:
        st.warning(
            "Se necesitan al menos **2 vueltas registradas** en el CSV para calcular una pendiente "
            "y entrenar la regresión lineal. Da 3 o 4 vueltas seguidas con desgaste activo y sube el nuevo archivo."
        )
        return

    # Controles interactivos de estrategia
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        margen_gas = st.slider("Reserva mínima de seguridad de gasolina (%)", 0, 20, 5)
    with col_s2:
        limite_llanta = st.slider("Umbral crítico de desgaste de llanta ('El precipicio' %)", 50, 95, 75)

    st.divider()
    col_izq, col_der = st.columns(2)

    pit_gas = None
    pit_llanta = None

    with col_izq:
        if "Combustible_pct" in resumen.columns:
            pit_gas = _entrenar_y_graficar(
                resumen, "Combustible_pct", "Combustible Restante (%)",
                umbral_critico=margen_gas, es_decreciente=True
            )

    with col_der:
        if "Desgaste_Max_pct" in resumen.columns:
            pit_llanta = _entrenar_y_graficar(
                resumen, "Desgaste_Max_pct", "Desgaste Máximo de Llantas (%)",
                umbral_critico=limite_llanta, es_decreciente=False
            )

    # Veredicto combinado de ingeniero de estrategia
    if pit_gas and pit_llanta:
        pit_definitivo = min(pit_gas, pit_llanta)
        motivo = "desgaste de llantas" if pit_llanta < pit_gas else "límite de combustible"
        st.success(
            f"🏁 **Veredicto de Estrategia:** Tu factor limitante es el **{motivo}**. "
            f"La ventana óptima para entrar a boxes es en la **Vuelta {pit_definitivo}**."
        )