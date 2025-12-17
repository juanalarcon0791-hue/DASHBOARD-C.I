import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import calendar

# --- CONFIGURACIÓN DE PÁGINA (ESTILO MBA) ---
st.set_page_config(
    page_title="Cauchos de Ingeniería - Dashboard",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
    <style>
    .metric-card {
        background-color: #f8f9fa;
        border-left: 5px solid #2c3e50;
        padding: 15px;
        border-radius: 5px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
    }
    .metric-title {
        color: #7f8c8d;
        font-size: 0.9rem;
        font-weight: bold;
        text-transform: uppercase;
    }
    .metric-value {
        color: #2c3e50;
        font-size: 1.8rem;
        font-weight: bold;
    }
    .metric-delta {
        font-size: 0.9rem;
        font-weight: bold;
    }
    /* Estilo para el título de la empresa en la sidebar */
    .company-title {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-bottom: 0px;
    }
    .company-subtitle {
        font-size: 0.9rem;
        color: #7f8c8d;
        margin-top: -5px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- FUNCIONES DE CARGA Y LIMPIEZA DE DATOS ---

@st.cache_data
def load_mock_data():
    """Genera datos de prueba basados en tu análisis previo si no se sube archivo."""
    # Simulamos la estructura de tus archivos reales
    fechas = pd.date_range(start="2023-01-01", end="2025-12-31", freq="D")
    
    # Lógica simplificada para replicar tus insights
    data = []
    import random
    
    cats = ['YAZAKI', 'TRAYLER', 'METALMECANICA']
    
    for fecha in fechas:
        # Añadir aleatoriedad controlada para simular tus datos
        cat = random.choice(cats)
        
        # Base value
        val = random.randint(100000, 5000000)
        
        # Ajustes según tus insights históricos
        if fecha.year == 2025 and cat == 'METALMECANICA':
            val *= 3.5 # Boom de Metalmecanica en 2025
        if fecha.year == 2025 and cat == 'YAZAKI' and fecha.month in [4, 9]:
            val = 0 # Meses caídos de Yazaki
            
        # Saltarse días para no tener ventas diarias (más realista B2B)
        if random.random() > 0.2: 
            data.append([fecha, "CLIENTE GENERICO", cat, val, val*1.19])

    df = pd.DataFrame(data, columns=['FECHA', 'CLIENTE', 'CATEGORIA', 'TOTAL', 'TOTAL CON IVA'])
    return df

@st.cache_data
def process_uploaded_file(uploaded_file):
    """Procesa CSV o Excel subido por el usuario."""
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file, delimiter=';', encoding='latin-1') # Encoding común en Latam
        else:
            df = pd.read_excel(uploaded_file)
            
        # Limpieza de columnas
        df.columns = df.columns.str.strip().str.upper()
        
        # Limpieza de Moneda (Manejo robusto de formatos como $ 1.200,00)
        def clean_currency(x):
            if isinstance(x, str):
                x = x.replace('$', '').replace(' ', '').replace('.', '').replace(',', '.')
                try:
                    return float(x)
                except ValueError:
                    return 0.0
            return x

        cols_to_clean = ['TOTAL', 'TOTAL CON IVA']
        for col in cols_to_clean:
            if col in df.columns:
                df[col] = df[col].apply(clean_currency)
        
        # Fecha
        df['FECHA'] = pd.to_datetime(df['FECHA'], dayfirst=True, errors='coerce')
        df = df.dropna(subset=['FECHA'])
        
        # Estandarización de Categoría
        df['CATEGORIA'] = df['CATEGORIA'].astype(str).str.upper().str.strip()
        
        return df
    except Exception as e:
        st.error(f"Error procesando el archivo: {e}")
        return pd.DataFrame()

# --- INTERFAZ SIDEBAR ---

# 1. BRANDING DE LA EMPRESA
# ==========================================
# INSTRUCCIÓN: Coloca tu archivo de logo (ej: logo.png) en la misma carpeta que app.py
# Y descomenta la siguiente línea:
# st.sidebar.image("logo.png", use_column_width=True) 

# Usamos un placeholder mientras agregas tu logo real:
st.sidebar.markdown('<p class="company-title">Cauchos de Ingeniería</p>', unsafe_allow_html=True)
st.sidebar.markdown('<p class="company-subtitle">Intelligence Dashboard</p>', unsafe_allow_html=True)
st.sidebar.markdown("---")
# ==========================================


st.sidebar.title("Configuración")

uploaded_file = st.sidebar.file_uploader("📂 Cargar Archivo de Ventas (CSV/Excel)", type=['csv', 'xlsx'])

if uploaded_file:
    df_raw = process_uploaded_file(uploaded_file)
    st.sidebar.success("Datos cargados correctamente")
else:
    df_raw = load_mock_data()
    st.sidebar.info("👀 Visualizando DATOS DE PRUEBA (Sube tu archivo para ver datos reales)")

if not df_raw.empty:
    # --- FILTROS GLOBALES ---
    df_raw['AÑO'] = df_raw['FECHA'].dt.year
    df_raw['MES'] = df_raw['FECHA'].dt.month
    df_raw['MES_NOMBRE'] = df_raw['FECHA'].dt.strftime('%B')
    
    # 1. Filtro IVA
    iva_mode = st.sidebar.radio("💰 Tipo de Moneda", ["Sin IVA", "Con IVA"])
    col_value = 'TOTAL CON IVA' if iva_mode == "Con IVA" else 'TOTAL'

    # 2. Filtro Años
    years_available = sorted(df_raw['AÑO'].unique())
    selected_years = st.sidebar.multiselect("📅 Seleccionar Años", years_available, default=years_available)
    
    # 3. Filtro Categorías
    cats_available = sorted(df_raw['CATEGORIA'].unique())
    selected_cats = st.sidebar.multiselect("🏭 Seleccionar Categorías", cats_available, default=cats_available)

    # --- FILTRADO DE DATOS ---
    df_filtered = df_raw[
        (df_raw['AÑO'].isin(selected_years)) & 
        (df_raw['CATEGORIA'].isin(selected_cats))
    ]

    # --- PALETA DE COLORES MBA ---
    # Definimos colores fijos para consistencia visual
    color_map = {
        'TRAYLER': '#3498db',       # Azul Profesional
        'YAZAKI': '#e67e22',        # Naranja Vivo
        'METALMECANICA': '#2ecc71', # Verde Esmeralda
        'OTROS': '#95a5a6'
    }

    # --- PÁGINA PRINCIPAL ---
    
    st.title("📈 Dashboard Ejecutivo de Ventas")
    st.markdown("---")

    # 1. TARJETAS KPI (Key Performance Indicators)
    total_sales = df_filtered[col_value].sum()
    avg_ticket = df_filtered[col_value].mean()
    
    # Cálculo de Variación vs Periodo Anterior (Lógica simple)
    # Comparar el año más reciente seleccionado vs el anterior
    current_year = max(selected_years) if selected_years else 0
    prev_year = current_year - 1
    
    sales_curr = df_raw[(df_raw['AÑO'] == current_year) & (df_raw['CATEGORIA'].isin(selected_cats))][col_value].sum()
    sales_prev = df_raw[(df_raw['AÑO'] == prev_year) & (df_raw['CATEGORIA'].isin(selected_cats))][col_value].sum()
    
    delta = 0
    if sales_prev > 0:
        delta = ((sales_curr - sales_prev) / sales_prev) * 100

    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Ventas Totales (Selección)</div>
            <div class="metric-value">${total_sales:,.0f}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        color_delta = "green" if delta >= 0 else "red"
        symbol = "▲" if delta >= 0 else "▼"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Crecimiento ({prev_year} vs {current_year})</div>
            <div class="metric-value" style="color:{color_delta}">{symbol} {delta:.2f}%</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        top_cat = df_filtered.groupby('CATEGORIA')[col_value].sum().idxmax()
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Categoría Líder</div>
            <div class="metric-value" style="font-size: 1.4rem">{top_cat}</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        # Calcular mejor mes
        best_month_idx = df_filtered.groupby('MES')[col_value].sum().idxmax()
        best_month_name = calendar.month_name[best_month_idx]
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Mes Estacional Fuerte</div>
            <div class="metric-value" style="font-size: 1.4rem">{best_month_name}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("###") # Espacio

    # --- ZONA DE GRÁFICOS NIVEL 1 ---
    
    c1, c2 = st.columns([2, 1])
    
    with c1:
        st.subheader("📊 Evolución Mensual Comparativa")
        # Agrupación para gráfico de líneas
        monthly_trend = df_filtered.groupby(['AÑO', 'MES', 'CATEGORIA'])[col_value].sum().reset_index()
        # Mapear nombres de meses para el eje X
        monthly_trend['MES_NOMBRE'] = monthly_trend['MES'].apply(lambda x: calendar.month_name[x])
        
        fig_line = px.line(
            monthly_trend, 
            x='MES', 
            y=col_value, 
            color='CATEGORIA', 
            line_dash='AÑO',
            markers=True,
            color_discrete_map=color_map,
            title="Tendencia de Ventas (Comparativa Categorías y Años)"
        )
        fig_line.update_layout(xaxis=dict(tickmode='linear', tick0=1, dtick=1, title="Mes"), height=400)
        st.plotly_chart(fig_line, use_container_width=True)
        
    with c2:
        st.subheader("🍩 Participación de Mercado")
        pie_data = df_filtered.groupby('CATEGORIA')[col_value].sum().reset_index()
        fig_pie = px.pie(
            pie_data, 
            values=col_value, 
            names='CATEGORIA', 
            color='CATEGORIA',
            color_discrete_map=color_map,
            hole=0.4
        )
        fig_pie.update_layout(height=400, showlegend=True)
        st.plotly_chart(fig_pie, use_container_width=True)

    # --- ZONA DE GRÁFICOS NIVEL 2 ---
    
    c3, c4 = st.columns(2)
    
    with c3:
        st.subheader("🌡️ Mapa de Calor (Seasonality)")
        # Pivot para Heatmap
        heatmap_data = df_filtered.groupby(['AÑO', 'MES'])[col_value].sum().reset_index()
        fig_heat = px.density_heatmap(
            heatmap_data, 
            x='MES', 
            y='AÑO', 
            z=col_value, 
            color_continuous_scale='Viridis',
            title="Intensidad de Ventas por Año/Mes"
        )
        fig_heat.update_layout(xaxis=dict(tickmode='linear', tick0=1, dtick=1))
        st.plotly_chart(fig_heat, use_container_width=True)

    with c4:
        st.subheader("📦 Distribución y Volatilidad (Boxplot)")
        fig_box = px.box(
            df_filtered, 
            x='AÑO', 
            y=col_value, 
            color='CATEGORIA',
            color_discrete_map=color_map,
            points="all",
            title="Dispersión de Ventas (Estabilidad vs Riesgo)"
        )
        st.plotly_chart(fig_box, use_container_width=True)

    # --- ZONA DE GRÁFICOS NIVEL 3 (VARIACIÓN) ---
    st.subheader("📉 Análisis de Crecimiento (Variación YoY)")
    
    # Preparar datos para gráfico de barras divergentes (Variación)
    # Agrupar por Mes y Año
    monthly_total = df_filtered.groupby(['AÑO', 'MES'])[col_value].sum().reset_index()
    pivot_var = monthly_total.pivot(index='MES', columns='AÑO', values=col_value).fillna(0)
    
    # Calcular variaciones si existen los años (tomamos los dos últimos seleccionados)
    if len(selected_years) >= 2:
        y_last = selected_years[-1]
        y_prev = selected_years[-2]
        
        pivot_var[f'Var % {y_prev}-{y_last}'] = ((pivot_var[y_last] - pivot_var[y_prev]) / pivot_var[y_prev]).replace([np.inf, -np.inf], 0).fillna(0) * 100
        
        # Plotear
        fig_var = px.bar(
            x=pivot_var.index, 
            y=pivot_var[f'Var % {y_prev}-{y_last}'],
            color=pivot_var[f'Var % {y_prev}-{y_last}'],
            color_continuous_scale=['red', 'yellow', 'green'],
            range_color=[-100, 100],
            title=f"Variación Porcentual Mensual ({y_prev} vs {y_last})",
            labels={'x': 'Mes', 'y': 'Variación %'}
        )
        fig_var.add_hline(y=0, line_dash="dash", line_color="black")
        fig_var.update_layout(xaxis=dict(tickmode='linear', tick0=1, dtick=1))
        st.plotly_chart(fig_var, use_container_width=True)
    else:
        st.info("Selecciona al menos dos años para ver el gráfico de variaciones comparativas.")

    # --- TABLAS DETALLADAS ---
    st.markdown("---")
    st.subheader("📑 Reporte Detallado (Tablas con Variaciones)")
    
    # Lógica para generar la tabla exacta que pediste (Mes x Año + Variaciones)
    pivot_table_full = df_filtered.groupby(['MES', 'AÑO'])[col_value].sum().unstack(level=1).fillna(0)
    
    # Calcular variaciones dinámicamente según años disponibles en los datos filtrados
    years_cols = sorted(pivot_table_full.columns.tolist())
    final_table = pivot_table_full.copy()
    
    # Mapeo de meses
    month_map_dict = {i: m for i, m in enumerate(calendar.month_name) if i > 0}
    final_table.index = final_table.index.map(month_map_dict)
    
    # Iterar años para calcular variaciones
    var_cols = []
    for i in range(len(years_cols) - 1):
        y_prev = years_cols[i]
        y_curr = years_cols[i+1]
        
        col_name_var = f"Var % {y_prev}-{y_curr}"
        var_cols.append(col_name_var)
        final_table[col_name_var] = ((final_table[y_curr] - final_table[y_prev]) / final_table[y_prev]).replace([np.inf, -np.inf], 0).fillna(0) * 100
    
    # Reordenar columnas para que queden intercaladas (Venta 23, Venta 24, Var 23-24...)
    ordered_cols = []
    for y in years_cols:
        ordered_cols.append(y)
        # Buscar si hay una columna de variación que empiece con este año como base
        related_vars = [vc for vc in var_cols if vc.startswith(f"Var % {y}-")]
        ordered_cols.extend(related_vars)
            
    final_table = final_table[ordered_cols]
    
    # Estilizado de la tabla con Pandas Styler (Highlight max/min en variaciones)
    st.dataframe(
        final_table.style.format(
            formatter={col: "${:,.0f}" for col in years_cols} | 
                      {col: "{:+.2f}%" for col in var_cols},
        ).background_gradient(
            subset=var_cols, # Solo colorear variaciones
            cmap="RdYlGn", 
            vmin=-100, 
            vmax=100
        ),
        use_container_width=True,
        height=500
    )

    # Botón de Descarga
    csv = final_table.to_csv().encode('utf-8')
    st.download_button(
        "📥 Descargar Tabla Consolidada (CSV)",
        csv,
        "reporte_ventas_cauchos_ingenieria.csv",
        "text/csv",
        key='download-csv'
    )

else:
    st.warning("Por favor sube un archivo CSV/Excel o espera a que se carguen los datos de prueba.")