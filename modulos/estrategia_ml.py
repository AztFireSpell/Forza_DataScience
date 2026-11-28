import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score


def _entrenar_y_graficar(resumen_df, col_y, nombre_metrica, umbral_critico, es_decreciente=True):
    """
    Entrena Regresión Lineal Simple: y = m*x + b
    Retorna un diccionario con los resultados del modelo.
    """
    X = resumen_df[["Vuelta"]].values
    y = resumen_df[col_y].values

    modelo = LinearRegression()
    modelo.fit(X, y)

    pendiente = modelo.coef_[0]
    intercepto = modelo.intercept_
    y_pred_hist = modelo.predict(X)
    r2 = r2_score(y, y_pred_hist) if len(y) > 2 else 1.0

    if (es_decreciente and pendiente >= -0.01) or (not es_decreciente and pendiente <= 0.01):
        st.info(
            f"No se detecta variación significativa en **{nombre_metrica}** "
            f"(pendiente = `{pendiente:.4f}` por vuelta). Verifica que el desgaste esté activo en Forza."
        )
        return None

    # Vuelta donde se cruza el umbral de seguridad: x = (umbral - b) / m
    vuelta_critica = (umbral_critico - intercepto) / pendiente
    vuelta_pit = max(1, int(np.floor(vuelta_critica)))
    vuelta_max_real = int(resumen_df["Vuelta"].max())

    # Si es combustible, también calculamos cuándo llega exactamente a 0% (tanque seco)
    vuelta_cero = (-intercepto / pendiente) if es_decreciente else None

    # Rango de proyección en X (limitado visualmente si se dispara a cientos de vueltas)
    x_fin = max(vuelta_critica + 1.5, vuelta_max_real + 2)
    if es_decreciente and vuelta_cero:
        x_fin = max(x_fin, vuelta_cero + 1)

    x_futuro = np.linspace(resumen_df["Vuelta"].min(), x_fin, 80)
    y_futuro = np.clip(modelo.predict(x_futuro.reshape(-1, 1)), 0, 100)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=resumen_df["Vuelta"], y=y,
        mode="markers+lines", name="Datos Reales",
        marker=dict(size=9, color="#00d2ff"),
        line=dict(color="rgba(0, 210, 255, 0.35)", width=1.5)
    ))

    fig.add_trace(go.Scatter(
        x=x_futuro, y=y_futuro,
        mode="lines", name=f"Regresión (m = {pendiente:+.2f}%/vuelta)",
        line=dict(color="#ffa500", dash="dash", width=2.5)
    ))

    fig.add_hline(
        y=umbral_critico, line_color="red", line_dash="dot",
        annotation_text=f"Límite seguridad ({umbral_critico}%)"
    )

    fig.add_vline(
        x=vuelta_critica, line_color="#ff4b4b", line_width=2,
        annotation_text=f"Cruza límite: V{vuelta_critica:.1f}"
    )

    if es_decreciente and vuelta_cero:
        fig.add_vline(
            x=vuelta_cero, line_color="#888888", line_dash="dash",
            annotation_text=f"Tanque 0%: V{vuelta_cero:.1f}",
            annotation_position="bottom right"
        )

    # Zoom inteligente en el eje Y para no aplastar gráficas con valores pequeños
    if es_decreciente:
        y_techo = min(105, max(y.max(), umbral_critico) * 1.25 + 2)
    else:
        y_techo = min(105, max(y.max(), umbral_critico) + 10)

    fig.update_layout(
        title=f"Predicción Lineal: {nombre_metrica}",
        xaxis_title="Número de Vuelta (x)",
        yaxis_title=f"{nombre_metrica} (y)",
        yaxis_range=[-0.5, y_techo],
        height=400,
        margin=dict(t=45, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Tasa por vuelta (m)", f"{pendiente:+.2f} %")
    c2.metric("Ajuste del modelo (R²)", f"{r2:.3f}")
    c3.metric("Parar en Boxes (según margen)", f"Vuelta {vuelta_pit}")

    if es_decreciente and vuelta_cero:
        if vuelta_critica < vuelta_max_real:
            st.warning(
                f"⚠️ En tu carrera real superaste tu reserva de {umbral_critico}% en la **vuelta {vuelta_critica:.1f}**. "
                f"Al ritmo actual, el tanque queda completamente vacío (0%) en la **vuelta {vuelta_cero:.2f}**."
            )
        else:
            st.caption(f"Tanque completamente seco (0%) proyectado en la vuelta **{vuelta_cero:.2f}**.")

    if not es_decreciente and vuelta_critica > vuelta_max_real * 5:
        st.caption(
            f"ℹ️ Nota de Ciencia de Datos: Proyectar {vuelta_max_real} vueltas hasta la vuelta {vuelta_critica:.0f} "
            "es una extrapolación larga; aquí solo confirma que tus llantas aguantan sobradas esta distancia."
        )

    return {
        "pendiente": pendiente,
        "intercepto": intercepto,
        "r2": r2,
        "vuelta_pit": vuelta_pit,
        "vuelta_critica": vuelta_critica,
        "vuelta_cero": vuelta_cero,
    }


def render_estrategia_ml(df: pd.DataFrame):
    st.subheader("🤖 Estrategia de Carrera con Regresión Lineal Simple")
    st.markdown(
        "Agrupamos el estado final de cada vuelta para entrenar un modelo $y = mx + b$ "
        "que calcula tu ritmo real de consumo y predice tu ventana óptima de **Pit Stop**."
    )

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
        st.warning("Se necesitan al menos **2 vueltas registradas** para entrenar la regresión lineal.")
        return

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        margen_gas = st.slider("Reserva mínima de seguridad de gasolina (%)", 0.0, 20.0, 5.0, step=0.5)
    with col_s2:
        limite_llanta = st.slider("Umbral crítico de desgaste de llanta ('El precipicio' %)", 50, 95, 75)

    st.divider()
    col_izq, col_der = st.columns(2)

    res_gas = None
    res_llanta = None

    with col_izq:
        if "Combustible_pct" in resumen.columns:
            res_gas = _entrenar_y_graficar(
                resumen, "Combustible_pct", "Combustible Restante (%)",
                umbral_critico=margen_gas, es_decreciente=True
            )

    with col_der:
        if "Desgaste_Max_pct" in resumen.columns:
            res_llanta = _entrenar_y_graficar(
                resumen, "Desgaste_Max_pct", "Desgaste Máximo de Llantas (%)",
                umbral_critico=limite_llanta, es_decreciente=False
            )

    if res_gas and res_llanta:
        pit_definitivo = min(res_gas["vuelta_pit"], res_llanta["vuelta_pit"])
        motivo = "desgaste de llantas" if res_llanta["vuelta_pit"] < res_gas["vuelta_pit"] else "límite de combustible"
        st.success(
            f"🏁 **Veredicto de Estrategia:** Tu factor limitante es el **{motivo}**. "
            f"Con tus márgenes actuales, la ventana segura para entrar a boxes es la **Vuelta {pit_definitivo}**."
        )

    # --- SIMULADOR DE CARGA INICIAL PARA PRÓXIMAS CARRERAS ---
    if res_gas:
        st.divider()
        st.subheader("⛽ Calculadora de Combustible para tu Próxima Carrera")
        st.markdown(
            f"Usando tu consumo real medido (**{abs(res_gas['pendiente']):.2f}% por vuelta**), "
            "calcula exactamente cuánta gasolina cargar en Forza para no arrastrar peso extra ni quedarte seco."
        )

        sc1, sc2 = st.columns(2)
        with sc1:
            vueltas_prox = st.number_input(
                "¿Cuántas vueltas durará tu próxima carrera?",
                min_value=1, max_value=100, value=int(resumen["Vuelta"].max())
            )
        with sc2:
            colchon_meta = st.slider(
                "Colchón extra al cruzar la meta (%)",
                min_value=0.5, max_value=10.0, value=1.5, step=0.5,
                help="Margen de seguridad por si aceleras más fuerte, peleas posición o haces una vuelta extra."
            )

        consumo_por_vuelta = abs(res_gas["pendiente"])
        gas_recomendada = (consumo_por_vuelta * vueltas_prox) + colchon_meta
        vueltas_max_tanque_lleno = (100.0 - colchon_meta) / consumo_por_vuelta

        if gas_recomendada <= 100.0:
            st.info(
                f"🎯 **Configuración recomendada en Forza:** Carga **{gas_recomendada:.1f}%** de combustible. "
                f"Con eso completas las **{vueltas_prox} vueltas** ({consumo_por_vuelta * vueltas_prox:.1f}%) "
                f"y cruzas la meta con un colchón seguro de **{colchon_meta:.1f}%** "
                f"(~{colchon_meta / consumo_por_vuelta:.2f} vueltas extra)."
            )
        else:
            paradas = int(np.floor(gas_recomendada / 100.0))
            st.warning(
                f"🛑 **Necesitas al menos {paradas} parada(s) en boxes:** Para {vueltas_prox} vueltas "
                f"requieres **{gas_recomendada:.1f}%** de gasolina. Un tanque al 100% con tu colchón de {colchon_meta:.1f}% "
                f"te alcanza para **{int(np.floor(vueltas_max_tanque_lleno))} vueltas** por tramo."
            )

    # --- DESGASTE INDIVIDUAL POR LLANTA (FL, FR, RL, RR) ---
    cols_llantas = ["Desgaste_FL", "Desgaste_FR", "Desgaste_RL", "Desgaste_RR"]
    if all(c in df.columns for c in cols_llantas):
        st.divider()
        st.subheader("🛞 Evolución de Desgaste por Llanta (FL, FR, RL, RR)")
        resumen_llantas = df.groupby("Vuelta", as_index=False)[cols_llantas].max()

        fig_llantas = go.Figure()
        etiquetas = {
            "Desgaste_FL": ("Delantera Izq (FL)", "#ff4b4b"),
            "Desgaste_FR": ("Delantera Der (FR)", "#ffa500"),
            "Desgaste_RL": ("Trasera Izq (RL)", "#00d2ff"),
            "Desgaste_RR": ("Trasera Der (RR)", "#00cc66"),
        }
        for col, (nombre, color) in etiquetas.items():
            fig_llantas.add_trace(go.Scatter(
                x=resumen_llantas["Vuelta"], y=resumen_llantas[col],
                mode="lines+markers", name=nombre, line=dict(color=color, width=2)
            ))

        fig_llantas.update_layout(
            xaxis_title="Vuelta",
            yaxis_title="Desgaste acumulado (%)",
            height=340,
            hovermode="x unified",
            margin=dict(t=20, b=20)
        )
        st.plotly_chart(fig_llantas, use_container_width=True)