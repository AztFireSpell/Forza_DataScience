import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# Configuración inicial de la página
st.set_page_config(page_title="Forza Telemetry Analyzer", page_icon="🏎️", layout="wide")

st.title("🏎️ Analizador de Telemetría - Forza Motorsport")
st.markdown("Sube el archivo CSV generado por tu script UDP para analizar tu trazada y puntos de frenado.")

# 1. Widget para cargar el archivo CSV directamente en la interfaz web
archivo_csv = st.file_uploader("Selecciona tu archivo de telemetría (CSV)", type=['csv'])

if archivo_csv is not None:
    # 2. Cargar los datos con Pandas
    df = pd.read_csv(archivo_csv)
    
    # 3. Crear tarjetas de métricas en la parte superior (estilo dashboard)
    col1, col2, col3 = st.columns(3)
    col1.metric("Velocidad Máxima", f"{df['Velocidad_kmh'].max():.1f} km/h")
    col2.metric("Muestras Capturadas", f"{len(df):,} pts")
    col3.metric("Promedio de Acelerador", f"{df['Acelerador_pct'].mean():.1f} %")
    
    st.divider()
    st.subheader("Mapa del Circuito y Análisis de Frenada")
    
    # 4. Generar la gráfica de Matplotlib
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # cmap='coolwarm' pinta de azul cuando el freno es 0% y rojo cuando es 100%
    grafico = ax.scatter(df['PositionX'], df['PositionZ'], 
                         c=df['Freno_pct'], cmap='coolwarm', 
                         s=15, alpha=0.8)
    
    plt.colorbar(grafico, label='Presión del Freno (%)')
    ax.set_title("Zonas de Frenado Intensivo (Rojo)")
    
    # Forzar proporciones 1:1 y quitar los ejes numéricos para simular un mapa
    ax.axis('equal')
    ax.axis('off')
    
    # 5. Renderizar la gráfica de Matplotlib dentro de Streamlit
    st.pyplot(fig)
    
    # 6. Opción desplegable para inspeccionar el DataFrame crudo
    with st.expander("Inspeccionar datos crudos (DataFrame)"):
        st.dataframe(df)

else:
    st.info("Esperando archivo... Ejecuta tu script UDP, da unas vueltas en Forza y sube el CSV generado aquí.")