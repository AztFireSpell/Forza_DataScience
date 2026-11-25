import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd


def render_telemetria_pedales(df_vuelta: pd.DataFrame, vuelta_num: int):
    st.subheader(f"⏱️ Telemetría de Conducción — Vuelta {vuelta_num}")

    eje_opcion = st.radio(
        "Eje horizontal (X):",
        ["Distancia en vuelta (metros)", "Tiempo (segundos)"],
        horizontal=True
    )

    if eje_opcion == "Distancia en vuelta (metros)":
        eje_x = df_vuelta["Distancia_Vuelta_m"]
        titulo_x = "Distancia recorrida en la vuelta (m)"
    else:
        eje_x = df_vuelta["Tiempo_Segundos"] - df_vuelta["Tiempo_Segundos"].iloc[0]
        titulo_x = "Tiempo transcurrido en la vuelta (s)"

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.45, 0.55],
        subplot_titles=("Velocidad (km/h)", "Inputs del Piloto: Acelerador vs Freno (%)")
    )

    fig.add_trace(
        go.Scatter(x=eje_x, y=df_vuelta["Velocidad_kmh"],
                   line=dict(color="#00d2ff", width=2), name="Velocidad (km/h)"),
        row=1, col=1
    )

    fig.add_trace(
        go.Scatter(x=eje_x, y=df_vuelta["Acelerador_pct"],
                   line=dict(color="#00cc66", width=1.5), fill="tozeroy",
                   fillcolor="rgba(0, 204, 102, 0.2)", name="Acelerador (%)"),
        row=2, col=1
    )

    fig.add_trace(
        go.Scatter(x=eje_x, y=df_vuelta["Freno_pct"],
                   line=dict(color="#ff3333", width=1.5), fill="tozeroy",
                   fillcolor="rgba(255, 51, 51, 0.25)", name="Freno (%)"),
        row=2, col=1
    )

    fig.update_xaxes(title_text=titulo_x, row=2, col=1)
    fig.update_yaxes(title_text="km/h", row=1, col=1)
    fig.update_yaxes(title_text="%", range=[0, 105], row=2, col=1)
    fig.update_layout(height=540, hovermode="x unified", margin=dict(t=35, b=20))

    st.plotly_chart(fig, use_container_width=True)
    st.caption("Tip: Haz clic y arrastra sobre cualquier zona roja para hacer zoom a una sola frenada y detectar overlap o dudas.")