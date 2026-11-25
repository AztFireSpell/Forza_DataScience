import streamlit as st
from modulos.procesamiento import cargar_y_procesar_csv, calcular_kpis_vuelta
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
st.markdown("Arquitectura modular para analizar telemetría UDP, diagnóstico de conducción y estrategia predictiva.")

archivo_csv = st.file_uploader("Sube tu archivo CSV capturado con `1_captura_udp.py`", type=["csv"])

if archivo_csv is not None:
    df = cargar_y_procesar_csv(archivo_csv)

    # --- BARRA LATERAL: SELECTOR DE VUELTA ---
    st.sidebar.header("🎛️ Controles de Sesión")
    vueltas_disponibles = sorted(df["Vuelta"].unique())
    vuelta_sel = st.sidebar.selectbox("Vuelta a inspeccionar:", vueltas_disponibles)
    df_vuelta = df[df["Vuelta"] == vuelta_sel]

    st.sidebar.divider()
    st.sidebar.metric("Total de Muestras (Sesión)", f"{len(df):,}")
    st.sidebar.metric("Vueltas Detectadas", len(vueltas_disponibles))

    # --- PANEL DE KPIS DEL PILOTO (DEBRIEF RÁPIDO) ---
    kpis = calcular_kpis_vuelta(df_vuelta)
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

    # --- PESTAÑAS MODULARES (1 PESTAÑA = 1 EPISODIO DE TU SERIE) ---
    tab1, tab2, tab3, tab4 = st.tabs([
        "🗺️ Mapa del Circuito",
        "⏱️ Pedales y Velocidad",
        "⚙️ Dinámica (RPM & G-Force)",
        "🤖 Estrategia ML (Regresión Lineal)"
    ])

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