import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from modulos.procesamiento import (
    cargar_y_procesar_csv,
    calcular_kpis_vuelta,
    generar_resumen_vueltas,
)
from modulos.mapa_circuito import render_mapa_circuito
from modulos.telemetria_pedales import render_telemetria_pedales
from modulos.dinamica_auto import render_dinamica_auto
from modulos.estrategia_ml import render_estrategia_ml

st.set_page_config(
    page_title="Forza Motorsport — Data Science Telemetry",
    page_icon="🏎️",
    layout="wide"
)

st.title("🏎️ Ingeniería de Carrera & Ciencia de Datos — Forza Motorsport")
st.markdown("Arquitectura modular para analizar telemetría UDP, comparativa de vueltas y estrategia predictiva.")

archivo_csv = st.file_uploader("Sube tu archivo CSV capturado con `1_captura_udp.py`", type=["csv"])

if archivo_csv is not None:
    df = cargar_y_procesar_csv(archivo_csv)
    resumen_vueltas = generar_resumen_vueltas(df)
    vueltas_disponibles = sorted(df["Vuelta"].unique())

    # --- BARRA LATERAL: CONTROLES Y ESTADO GENERAL DE SESIÓN ---
    st.sidebar.header("🎛️ Controles de Sesión")
    vuelta_sel = st.sidebar.selectbox(
        "Vuelta para análisis detallado:",
        vueltas_disponibles,
        help="Aplica a las pestañas de Mapa, Pedales y Dinámica."
    )
    df_vuelta = df[df["Vuelta"] == vuelta_sel]

    st.sidebar.divider()
    st.sidebar.metric("Total de Muestras", f"{len(df):,}")
    st.sidebar.metric("Vueltas Registradas", len(vueltas_disponibles))

    if "Combustible_pct" in df.columns:
        gas_inicial = df["Combustible_pct"].iloc[0]
        gas_final = df["Combustible_pct"].iloc[-1]
        st.sidebar.divider()
        st.sidebar.markdown("**⛽ Combustible (Sesión completa)**")
        st.sidebar.metric(
            "Gasolina Final",
            f"{gas_final:.2f} %",
            delta=f"{gas_final - gas_inicial:.2f} % (Inicio: {gas_inicial:.1f}%)"
        )

    cols_llantas = ["Desgaste_FL", "Desgaste_FR", "Desgaste_RL", "Desgaste_RR"]
    if all(c in df_vuelta.columns for c in cols_llantas):
        st.sidebar.divider()
        st.sidebar.markdown(f"**🛞 Desgaste fin de Vuelta {vuelta_sel}**")
        l1, l2 = st.sidebar.columns(2)
        l1.metric("FL", f"{df_vuelta['Desgaste_FL'].iloc[-1]:.2f}%")
        l2.metric("FR", f"{df_vuelta['Desgaste_FR'].iloc[-1]:.2f}%")
        l3, l4 = st.sidebar.columns(2)
        l3.metric("RL", f"{df_vuelta['Desgaste_RL'].iloc[-1]:.2f}%")
        l4.metric("RR", f"{df_vuelta['Desgaste_RR'].iloc[-1]:.2f}%")

    # --- KPIS RÁPIDOS DE LA VUELTA SELECCIONADA ---
    kpis = calcular_kpis_vuelta(df_vuelta)
    st.caption(f"Métricas rápidas de la **Vuelta {vuelta_sel}** seleccionada en la barra lateral:")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Vel. Máxima", f"{kpis['vel_max']:.1f} km/h")
    c2.metric("Duración Vuelta", f"{kpis['duracion_seg']:.2f} s")
    c3.metric("Coasting (Tiempo Muerto)", f"{kpis['coasting_pct']:.1f} %")
    c4.metric("Overlap (Acel + Freno)", f"{kpis['overlap_pct']:.1f} %")
    if kpis["perdida_agarre_pct"] is not None:
        c5.metric("Pérdida de Agarre", f"{kpis['perdida_agarre_pct']:.1f} %")
    else:
        c5.metric("RPM Máximas", f"{kpis['rpm_max']:.0f}")

    st.divider()

    # --- PESTAÑAS MODULARES ---
    tab0, tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Resumen de Carrera",
        "🗺️ Mapa del Circuito",
        "⏱️ Pedales y Velocidad",
        "⚙️ Dinámica (RPM & G-Force)",
        "🤖 Estrategia ML (Regresión Lineal)"
    ])

    # --- PESTAÑA 0: COMPARATIVA GENERAL DE TODAS LAS VUELTAS ---
    with tab0:
        st.subheader("📊 Comparativa de Desempeño Vuelta por Vuelta")
        st.caption(
            "Las celdas resaltadas en **verde** indican tu mejor marca de la sesión en cada métrica "
            "(menor tiempo, menor coasting/overlap/pérdida de agarre y mayor velocidad máxima)."
        )

        # Definimos qué columnas son "mejor cuanto más bajo" y cuáles "mejor cuanto más alto"
        cols_menor_mejor = [
            c for c in ["Duración (s)", "Coasting (%)", "Overlap (%)", "Pérdida Agarre (%)"]
            if c in resumen_vueltas.columns
        ]
        cols_mayor_mejor = [
            c for c in ["Vel. Máx (km/h)"]
            if c in resumen_vueltas.columns
        ]

        estilo_verde = "background-color: rgba(0, 204, 102, 0.28); font-weight: bold;"
        tabla_estilizada = (
            resumen_vueltas.style
            .highlight_min(subset=cols_menor_mejor, props=estilo_verde)
            .highlight_max(subset=cols_mayor_mejor, props=estilo_verde)
            .format({
                "Duración (s)": "{:.2f}",
                "Vel. Máx (km/h)": "{:.1f}",
                "Coasting (%)": "{:.1f}",
                "Overlap (%)": "{:.1f}",
                "Pérdida Agarre (%)": "{:.1f}",
                "Consumo Vuelta (%)": "{:.2f}",
                "Combustible Fin (%)": "{:.2f}",
                "Desgaste Máx (%)": "{:.2f}",
            }, na_rep="-")
        )

        st.dataframe(tabla_estilizada, use_container_width=True, hide_index=True)

        # Gráfica combinada: Ritmo de vuelta vs Caída de gasolina
        st.subheader("📈 Evolución de Ritmo y Caída de Combustible")
        fig_evol = make_subplots(specs=[[{"secondary_y": True}]])

        fig_evol.add_trace(
            go.Bar(
                x=resumen_vueltas["Vuelta"],
                y=resumen_vueltas["Duración (s)"],
                name="Duración de Vuelta (s)",
                marker_color="rgba(0, 210, 255, 0.55)"
            ),
            secondary_y=False
        )

        if "Combustible Fin (%)" in resumen_vueltas.columns:
            fig_evol.add_trace(
                go.Scatter(
                    x=resumen_vueltas["Vuelta"],
                    y=resumen_vueltas["Combustible Fin (%)"],
                    name="Combustible Restante (%)",
                    mode="lines+markers+text",
                    text=[f"{v:.1f}%" for v in resumen_vueltas["Combustible Fin (%)"]],
                    textposition="top center",
                    line=dict(color="#ffa500", width=3),
                    marker=dict(size=9)
                ),
                secondary_y=True
            )

        fig_evol.update_xaxes(title_text="Vuelta", dtick=1)
        fig_evol.update_yaxes(title_text="Duración (segundos)", secondary_y=False)
        fig_evol.update_yaxes(title_text="Combustible Restante (%)", secondary_y=True)
        fig_evol.update_layout(height=420, hovermode="x unified", margin=dict(t=25, b=20))

        st.plotly_chart(fig_evol, use_container_width=True)

    with tab1:
        render_mapa_circuito(df_vuelta, vuelta_sel)

    with tab2:
        render_telemetria_pedales(df_vuelta, vuelta_sel)

    with tab3:
        render_dinamica_auto(df_vuelta, vuelta_sel)

    with tab4:
        render_estrategia_ml(df)

else:
    st.info("Ejecuta `python3 1_captura_udp.py`, da al menos 3 vueltas en Forza y sube el archivo CSV generado en la carpeta `datos/`.")