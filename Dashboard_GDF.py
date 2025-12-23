import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# Configuración de la página
st.set_page_config(page_title="GDF Executive Dashboard", layout="wide")

st.title("📊 GDF Senior Executive Dashboard")
st.markdown("---")

# Función para cargar datos con detección dinámica de columnas
@st.cache_data
def load_data():
    # Busca el archivo en la carpeta actual
    file_path = 'GDF_Senior_Executive_Final_Report_v14.xlsx'
    
    if not os.path.exists(file_path):
        return None

    df = pd.read_excel(file_path, sheet_name='Master_Data')
    
    # Buscador dinámico de columnas para evitar el error 'Usage'
    # Identifica la columna de energía
    usage_keywords = ['usage', 'kwh', 'estimated']
    usage_col = next((c for c in df.columns if any(k in c.lower() for k in usage_keywords)), None)
    
    # Identifica la columna de fecha
    date_keywords = ['reportdate', 'cancel date', 'date']
    date_col = next((c for c in df.columns if any(k in c.lower() for k in date_keywords)), None)

    if usage_col:
        df = df.rename(columns={usage_col: 'Usage'})
    if date_col:
        df = df.rename(columns={date_col: 'ReportDate'})
        df['ReportDate'] = pd.to_datetime(df['ReportDate'], errors='coerce')
        df['Month'] = df['ReportDate'].dt.month

    return df

try:
    df = load_data()

    if df is None:
        st.error("❌ No se encontró el archivo 'GDF_Senior_Executive_Final_Report_v14.xlsx'. Ejecuta primero tu script de automatización.")
    else:
        # ==========================================
        # FILTROS LATERALES
        # ==========================================
        st.sidebar.header("Filtros Globales")
        status_list = df['Status'].unique().tolist()
        status_filter = st.sidebar.multiselect("Filtrar por Status", options=status_list, default=status_list)
        df_filtered = df[df['Status'].isin(status_filter)]

        # ==========================================
        # SECCIÓN 1: KPI'S PRINCIPALES (Solomon & Payout)
        # ==========================================
        col1, col2, col3 = st.columns(3)
        
        # Lógica Solomon (basada en el Task 1)
        solomon_efforts = df[df['Denomination'] == "Solomons acquisition efforts"]['Usage'].sum()
        delta = solomon_efforts - 572000
        payout = delta * 0.123

        with col1:
            st.metric("Current Solomon Efforts (kWh)", f"{solomon_efforts:,.2f}")
        with col2:
            st.metric("Extra Efforts (Delta)", f"{delta:,.2f}")
        with col3:
            st.metric("Total Payout (@0.123)", f"${payout:,.2f}")

        st.markdown("---")

        # ==========================================
        # SECCIÓN 2: CHURN VELOCITY (Gráfico de barras)
        # ==========================================
        st.subheader("III. Churn Velocity & Trend Analysis")
        
        # Filtrar bajas (Cancelados, Pendientes, etc)
        churn_trend = df[df['Status'].str.contains('Cancel|Pending|Submitted', na=False, case=False)].copy()
        
        if not churn_trend.empty:
            churn_monthly = churn_trend.groupby('Month').agg({'Usage': 'sum', 'Status': 'count'}).reset_index()
            churn_monthly.columns = ['Mes', 'kWh Lost', 'Qty Cancelled']

            fig_churn = px.bar(churn_monthly, x='Mes', y='kWh Lost', 
                               title="Volumen de Energía Perdida por Mes",
                               text_auto='.2s', 
                               color_discrete_sequence=['#1F4E78'])
            st.plotly_chart(fig_churn, use_container_width=True)
        else:
            st.info("No hay datos de cancelación para mostrar en la tendencia.")

        # ==========================================
        # SECCIÓN 3: STATUS Y RAZONES
        # ==========================================
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("II. Status Distribution")
            fig_status = px.pie(df_filtered, names='Status', hole=0.4, 
                                color_discrete_sequence=px.colors.qualitative.Safe)
            st.plotly_chart(fig_status)

        with col_right:
            st.subheader("IV. Cancel Reasons Analysis")
            if 'Cancel Reason' in df.columns:
                reason_counts = churn_trend['Cancel Reason'].value_counts().reset_index()
                reason_counts.columns = ['Reason', 'Count']
                fig_reasons = px.bar(reason_counts.head(10), x='Count', y='Reason', orientation='h',
                                     color='Count', color_continuous_scale='Blues')
                st.plotly_chart(fig_reasons)
            else:
                st.warning("Columna 'Cancel Reason' no encontrada.")

except Exception as e:
    st.error(f"⚠️ Error al cargar el Dashboard: {e}")