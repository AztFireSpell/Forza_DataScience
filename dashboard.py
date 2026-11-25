import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Forza Telemetry Analyzer", page_icon="🏎️", layout="wide")
st.title("🏎️ Analizador Interactivo de Telemetría - Forza")

archivo_csv = st.file_uploader("Sube tu archivo CSV de telemetría", type=['csv'])

if archivo_csv is not None:
    df = pd.read_csv(archivo_csv)
    df['Tiempo_Segundos'] = (df['TimestampMS'] - df['TimestampMS'].iloc[0]) / 1000.0

    # --- ALGORITMO DE SEGMENTACIÓN DE VUELTAS ---
    meta_x = df['PositionX'].iloc[0]
    meta_z = df['PositionZ'].iloc[0]
    
    df['Distancia_Meta'] = np.sqrt((df['PositionX'] - meta_x)**2 + (df['PositionZ'] - meta_z)**2)
    
    vueltas = []
    vuelta_actual = 1
    ultimo_tiempo_cruce = 0
    
    for i, row in df.iterrows():
        if row['Distancia_Meta'] < 15.0 and (row['Tiempo_Segundos'] - ultimo_tiempo_cruce) > 30.0:
            vuelta_actual += 1
            ultimo_tiempo_cruce = row['Tiempo_Segundos']
        vueltas.append(vuelta_actual)
        
    df['Vuelta'] = vueltas
    # --------------------------------------------

    vuelta_seleccionada = st.selectbox("Selecciona la vuelta a analizar:", options=df['Vuelta'].unique())
    df_vuelta = df[df['Vuelta'] == vuelta_seleccionada]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Velocidad Máxima", f"{df_vuelta['Velocidad_kmh'].max():.1f} km/h")
    col2.metric("Muestras de la Vuelta", f"{len(df_vuelta):,}")
    col3.metric("Uso Promedio Freno", f"{df_vuelta['Freno_pct'].mean():.1f} %")
    if 'RPM_Actual' in df_vuelta.columns:
        col4.metric("RPM Máximas", f"{df_vuelta['RPM_Actual'].max():.0f}")

    st.divider()

    # --- 1. MAPA DEL CIRCUITO ---
    st.subheader(f"🗺️ Trazada y Mapa de Calor - Vuelta {vuelta_seleccionada}")
    fig_map = px.scatter(df_vuelta, x='PositionX', y='PositionZ', color='Freno_pct', 
                         color_continuous_scale='bluered',
                         hover_data=['Velocidad_kmh', 'Tiempo_Segundos'],
                         opacity=0.8)
    
    fig_map.update_yaxes(scaleanchor="x", scaleratio=1)
    fig_map.update_layout(height=600, plot_bgcolor='rgba(0,0,0,0.05)')
    st.plotly_chart(fig_map, use_container_width=True)

    st.divider()

    # --- 2. SERIES DE TIEMPO ---
    st.subheader(f"⏱️ Telemetría Detallada - Vuelta {vuelta_seleccionada}")
    fig_tel = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                            vertical_spacing=0.05, row_heights=[0.4, 0.6])

    fig_tel.add_trace(go.Scatter(x=df_vuelta['Tiempo_Segundos'], y=df_vuelta['Velocidad_kmh'], 
                                 line=dict(color='#00d2ff', width=2), name='Velocidad (km/h)'), row=1, col=1)
    
    fig_tel.add_trace(go.Scatter(x=df_vuelta['Tiempo_Segundos'], y=df_vuelta['Acelerador_pct'], 
                                 line=dict(color='#00ff00', width=1.5), fill='tozeroy', 
                                 name='Acelerador (%)'), row=2, col=1)
    fig_tel.add_trace(go.Scatter(x=df_vuelta['Tiempo_Segundos'], y=df_vuelta['Freno_pct'], 
                                 line=dict(color='#ff0000', width=1.5), fill='tozeroy', 
                                 name='Freno (%)'), row=2, col=1)

    fig_tel.update_layout(height=500, hovermode="x unified", margin=dict(t=10, b=10))
    st.plotly_chart(fig_tel, use_container_width=True)

    st.divider()

    # --- 3. HISTOGRAMA DE RPM Y CÍRCULO DE FRICCIÓN ---
    col_izq, col_der = st.columns(2)
    
    if 'RPM_Actual' in df_vuelta.columns:
        with col_izq:
            st.subheader(f"⚙️ Distribución de RPM - Vuelta {vuelta_seleccionada}")
            fig_rpm = px.histogram(df_vuelta, x="RPM_Actual", nbins=50, 
                                   color_discrete_sequence=['#ffa500'])
            fig_rpm.update_layout(bargap=0.1)
            st.plotly_chart(fig_rpm, use_container_width=True)

    if 'g_lateral' in df_vuelta.columns and 'g_longitudinal' in df_vuelta.columns:
        with col_der:
            st.subheader(f"🎯 Círculo de Fricción - Vuelta {vuelta_seleccionada}")
            fig_g = px.scatter(df_vuelta, x='g_lateral', y='g_longitudinal', 
                               color='Velocidad_kmh', color_continuous_scale='Viridis',
                               opacity=0.6)
            
            fig_g.update_xaxes(range=[-2, 2], zeroline=True, zerolinecolor='gray')
            fig_g.update_yaxes(range=[-2, 2], zeroline=True, zerolinecolor='gray', scaleanchor="x", scaleratio=1)
            st.plotly_chart(fig_g, use_container_width=True)

else:
    st.info("Esperando archivo... Sube el CSV para visualizar los datos interactivos.")