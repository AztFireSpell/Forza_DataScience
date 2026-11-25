import streamlit as st
import plotly.express as px
import pandas as pd


def render_mapa_circuito(df_vuelta: pd.DataFrame, vuelta_num: int):
    st.subheader(f"🗺️ Mapa del Circuito y Análisis Espacial — Vuelta {vuelta_num}")

    opciones = {
        "Presión de Freno (%)": ("Freno_pct", "bluered"),
        "Velocidad (km/h)": ("Velocidad_kmh", "Turbo"),
        "Acelerador (%)": ("Acelerador_pct", "Viridis"),
    }
    if "Slip_Max" in df_vuelta.columns:
        opciones["Pérdida de Agarre (Slip > 1.0)"] = ("Slip_Max", "Inferno")

    metrica_label = st.radio(
        "Colorear trazada por:",
        list(opciones.keys()),
        horizontal=True
    )
    columna, escala = opciones[metrica_label]

    hover_cols = [c for c in ["Velocidad_kmh", "Freno_pct", "Acelerador_pct", "Marcha", "Distancia_Vuelta_m"] if c in df_vuelta.columns]

    fig = px.scatter(
        df_vuelta,
        x="PositionX",
        y="PositionZ",
        color=columna,
        color_continuous_scale=escala,
        hover_data=hover_cols,
        opacity=0.85
    )

    # Proporción 1:1 para que la geometría del circuito no se deforme
    fig.update_yaxes(scaleanchor="x", scaleratio=1, visible=False)
    fig.update_xaxes(visible=False)
    fig.update_layout(
        height=550,
        margin=dict(l=10, r=10, t=20, b=10),
        plot_bgcolor="rgba(0,0,0,0.03)"
    )

    st.plotly_chart(fig, use_container_width=True)