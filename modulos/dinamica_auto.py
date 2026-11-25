import streamlit as st
import plotly.express as px
import pandas as pd


def render_dinamica_auto(df_vuelta: pd.DataFrame, vuelta_num: int):
    st.subheader(f"⚙️ Dinámica del Motor y Chasis — Vuelta {vuelta_num}")

    col_izq, col_der = st.columns(2)

    with col_izq:
        if "RPM_Actual" in df_vuelta.columns:
            st.markdown("**Distribución de RPM (Uso de la banda de potencia)**")
            fig_rpm = px.histogram(
                df_vuelta, x="RPM_Actual", nbins=45,
                color_discrete_sequence=["#ffa500"]
            )
            if "RPM_Max" in df_vuelta.columns and df_vuelta["RPM_Max"].max() > 0:
                linea_roja = df_vuelta["RPM_Max"].max()
                fig_rpm.add_vline(
                    x=linea_roja, line_dash="dash", line_color="red",
                    annotation_text="Línea Roja", annotation_position="top left"
                )
            fig_rpm.update_layout(
                bargap=0.08,
                xaxis_title="RPM",
                yaxis_title="Frecuencia (muestras)",
                height=420
            )
            st.plotly_chart(fig_rpm, use_container_width=True)
        else:
            st.info("El CSV no contiene la columna `RPM_Actual`.")

    with col_der:
        if "G_Lateral" in df_vuelta.columns and "G_Longitudinal" in df_vuelta.columns:
            st.markdown("**Círculo de Fricción (Fuerzas G)**")
            fig_g = px.scatter(
                df_vuelta,
                x="G_Lateral",
                y="G_Longitudinal",
                color="Velocidad_kmh",
                color_continuous_scale="Viridis",
                opacity=0.6
            )

            # Círculos de referencia física (1.0 G y 1.5 G)
            for radio, color in [(1.0, "rgba(255,255,255,0.4)"), (1.5, "rgba(255,100,100,0.4)")]:
                fig_g.add_shape(
                    type="circle", xref="x", yref="y",
                    x0=-radio, y0=-radio, x1=radio, y1=radio,
                    line=dict(color=color, dash="dot")
                )

            fig_g.update_xaxes(range=[-2.2, 2.2], zeroline=True, title="G Lateral (Curva)")
            fig_g.update_yaxes(
                range=[-2.2, 2.2], zeroline=True, title="G Longitudinal (Freno / Acel)",
                scaleanchor="x", scaleratio=1
            )
            fig_g.update_layout(height=420)
            st.plotly_chart(fig_g, use_container_width=True)
        else:
            st.info("El CSV no contiene columnas `G_Lateral` y `G_Longitudinal`.")

    # Diagnóstico rápido de suspensión si existe en el CSV
    if "Susp_Max" in df_vuelta.columns:
        topes = (df_vuelta["Susp_Max"] >= 0.98).sum()
        if topes > 0:
            st.warning(
                f"⚠️ **Alerta de Chasis:** La suspensión hizo tope (`>= 98%`) en **{topes} muestras** "
                "durante esta vuelta. Considera endurecer resortes o subir ligeramente la altura del auto."
            )
        else:
            st.success("✅ **Chasis saludable:** La suspensión no hizo tope en ningún punto de esta vuelta.")