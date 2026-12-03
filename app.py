import streamlit as st
import pandas as pd
import plotly.express as px
import re

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Panel Docente y Curricular | La Voz de la Academia",
    page_icon="🏛️",
    layout="wide"
)

AZUL_UNAM = "#002B7A"
ORO_UNAM = "#D59F0F"
TEXTO_OSCURO = "#0F172A"
TEXTO_SECUNDARIO = "#334155"
FONDO_CLARO = "#FFFFFF"
FONDO_TARJETA = "#F8FAFC"

GID_HDF = "1119259925"

# --- ESTILOS INSTITUCIONALES DE ALTO CONTRASTE ---
st.markdown(f"""
    <style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        background-color: {FONDO_CLARO} !important;
        color: {TEXTO_OSCURO} !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {FONDO_TARJETA} !important;
        border-right: 1px solid #CBD5E1;
    }}
    .titulo-principal {{
        color: {AZUL_UNAM} !important;
        font-weight: 800;
        font-size: 2.05rem;
        margin-bottom: 0.2rem;
        border-bottom: 3px solid {ORO_UNAM};
        padding-bottom: 0.4rem;
    }}
    .subtitulo {{
        color: {TEXTO_SECUNDARIO} !important;
        font-size: 1.05rem;
        margin-top: 0.5rem;
        margin-bottom: 1.1rem;
    }}
    div[data-testid="stMetric"] {{
        background-color: {FONDO_TARJETA} !important;
        border: 1px solid #CBD5E1 !important;
        border-left: 5px solid {AZUL_UNAM} !important;
        padding: 1rem;
        border-radius: 6px;
    }}
    div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] > div {{
        color: {AZUL_UNAM} !important;
        font-weight: 800 !important;
    }}
    div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {{
        color: {TEXTO_OSCURO} !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
    }}
    h1, h2, h3 {{
        color: {AZUL_UNAM} !important;
    }}
    button[data-baseweb="tab"] p {{
        font-weight: 700 !important;
        font-size: 1rem !important;
    }}
    </style>
""", unsafe_allow_html=True)

# --- ENCABEZADO ---
st.markdown('<div class="titulo-principal">La Voz de la Academia — Inteligencia Docente y Curricular</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitulo">Seguimiento de la red inter-planteles y sistematización para la revisión del Programa 1618 (ENP)</div>', unsafe_allow_html=True)

# --- UTILIDADES DE URL Y LECTURA ---
def build_hdf_url(base_url: str, gid_hdf: str) -> str:
    if not base_url:
        return ""
    if "gid=" in base_url:
        return re.sub(r"gid=\d+", f"gid={gid_hdf}", base_url)
    match = re.search(r"/d/([a-zA-Z0-9-_]+)", base_url)
    if match:
        sheet_id = match.group(1)
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid_hdf}"
    return ""

@st.cache_data(ttl=180)
def load_padron_data(sheet_csv_url: str) -> pd.DataFrame:
    df = pd.read_csv(sheet_csv_url)
    if df.empty:
        return pd.DataFrame(columns=["timestamp", "email", "nombre_grado", "plantel", "intereses", "grado"])
    df = df.iloc[:, :5].copy()
    df.columns = ["timestamp", "email", "nombre_grado", "plantel", "intereses"]
    df = df.dropna(subset=["email"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], dayfirst=True, errors="coerce")
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df = df.sort_values("timestamp").drop_duplicates(subset=["email"], keep="last")

    def extract_degree(text):
        t = str(text).lower()
        if re.search(r'\b(dr|dra|doctor|doctora)\b', t):
            return "Doctorado"
        elif re.search(r'\b(mtro|mtra|maestro|maestra|msc)\b', t):
            return "Maestría"
        elif re.search(r'\b(lic|licenciado|licenciada)\b', t):
            return "Licenciatura"
        return "No especificado"

    df["grado"] = df["nombre_grado"].apply(extract_degree)
    df["plantel"] = df["plantel"].fillna("Sin especificar").astype(str).str.strip()
    df["intereses"] = df["intereses"].fillna("Sin especificar").astype(str)
    return df

@st.cache_data(ttl=180)
def load_hdf_data(hdf_csv_url: str) -> pd.DataFrame:
    df = pd.read_csv(hdf_csv_url)
    if df.empty or len(df.columns) < 5:
        return pd.DataFrame(columns=["timestamp", "docente", "unidad", "tipo", "propuesta"])
    # Detecta si Google Forms incluyó columna de correo o solo Marca temporal + 4 preguntas
    if len(df.columns) >= 6:
        df = df.iloc[:, [0, 2, 3, 4, 5]].copy()
    else:
        df = df.iloc[:, :5].copy()
    df.columns = ["timestamp", "docente", "unidad", "tipo", "propuesta"]
    df = df.dropna(subset=["unidad", "propuesta"], how="all")
    df["timestamp"] = pd.to_datetime(df["timestamp"], dayfirst=True, errors="coerce")
    df["docente"] = df["docente"].fillna("No especificado").astype(str).str.strip()
    df["unidad"] = df["unidad"].fillna("Sin clasificar").astype(str).str.strip()
    df["tipo"] = df["tipo"].fillna("Sin especificar").astype(str).str.strip()
    df["propuesta"] = df["propuesta"].fillna("").astype(str).str.strip()
    return df.sort_values("timestamp", ascending=False)

# --- BARRA LATERAL ---
with st.sidebar:
    st.markdown(f"<h3 style='color:{AZUL_UNAM};'>Opciones del Panel</h3>", unsafe_allow_html=True)
    default_url = st.secrets.get("SHEET_URL", "") if hasattr(st, "secrets") else ""
    sheet_url = st.text_input(
        "Enlace de la hoja de respuestas",
        value=default_url,
        type="password",
        help="Conectado automáticamente a ambas pestañas del libro de respuestas."
    )
    if st.button("🔄 Actualizar registros ahora", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.caption("Los datos de ambas pestañas se sincronizan automáticamente cada 3 minutos conforme entran respuestas en el portal.")

if not sheet_url:
    st.warning("No se detectó el enlace de la hoja de respuestas en la configuración.")
    st.stop()

hdf_url = build_hdf_url(sheet_url, GID_HDF)

# --- PESTAÑAS PRINCIPALES ---
tab_red, tab_hdf = st.tabs([
    "1. Red Docente y Cobertura",
    "2. Revisión Curricular · HDF (Clave 1618)"
])

# ==============================================================================
# PESTAÑA 1: RED DOCENTE Y COBERTURA
# ==============================================================================
with tab_red:
    with st.expander("📖 ¿Cómo leer y usar este tablero? (Guía rápida)", expanded=False):
        st.markdown("""
        Este panel reúne automáticamente las respuestas del registro general de la red docente:
        * **Indicadores superiores:** Muestran cuántos profesores se han sumado en total, en cuántos planteles tenemos presencia y qué porcentaje busca actualización o desea participar activamente en mesas y propuestas de programas.
        * **Gráficas centrales:** Permiten ver de un vistazo en qué planteles hay mayor participación (izquierda) y qué temas o actividades solicita más el profesorado (derecha).
        * **Directorio y filtros inferiores:** Sirven para ubicar rápidamente a colegas de un plantel específico o con posgrado dispuesto a colaborar, y descargar sus correos en una lista de Excel/CSV.
        """)

    try:
        df = load_padron_data(sheet_url)
        st.success(f"Padrón conectado correctamente · {len(df)} profesores registrados hasta el momento.")
    except Exception as e:
        st.error(f"No se pudo leer el padrón docente. Verifica permisos de lectura. Detalle: {e}")
        st.stop()

    total_docentes = len(df)
    planteles_activos = df["plantel"].nunique() if not df.empty else 0
    intereses_series = df["intereses"].str.split(", ").explode() if not df.empty else pd.Series(dtype=str)

    demanda_act = df["intereses"].str.contains("técnica|actualización|ia", case=False, na=False).sum() if not df.empty else 0
    ida_pct = (demanda_act / total_docentes * 100) if total_docentes > 0 else 0

    colaboradores_activos = df[
        (df["grado"].isin(["Doctorado", "Maestría"])) &
        (df["intereses"].str.contains("Proponer ponencia", case=False, na=False))
    ] if not df.empty else pd.DataFrame()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Profesores Registrados", total_docentes)
    col2.metric("Planteles Participantes", f"{planteles_activos} de 12")
    col3.metric("Interés en Actualización e IA", f"{ida_pct:.1f}%")
    col4.metric("Docentes para Mesas y Programas", len(colaboradores_activos))

    st.divider()

    c_left, c_right = st.columns([1.15, 1])

    with c_left:
        st.subheader("1. Participación por Plantel")
        st.caption("Muestra cuántos profesores se han sumado en cada plantel para identificar dónde convocar reuniones.")
        if not df.empty:
            plantel_counts = df["plantel"].value_counts().reset_index()
            plantel_counts.columns = ["Plantel", "Profesores"]
            fig_plantel = px.bar(
                plantel_counts.sort_values("Profesores", ascending=True),
                x="Profesores", y="Plantel", orientation="h", text="Profesores",
                color_discrete_sequence=[AZUL_UNAM]
            )
            fig_plantel.update_traces(textfont=dict(color="#FFFFFF", size=14))
            fig_plantel.update_layout(
                plot_bgcolor=FONDO_CLARO, paper_bgcolor=FONDO_CLARO,
                font=dict(color=TEXTO_OSCURO, size=13),
                xaxis=dict(fixedrange=True, showgrid=True, gridcolor="#CBD5E1", dtick=1, tickfont=dict(color=TEXTO_OSCURO)),
                yaxis=dict(fixedrange=True, tickfont=dict(color=TEXTO_OSCURO)),
                margin=dict(l=0, r=20, t=10, b=0), height=350
            )
            st.plotly_chart(fig_plantel, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Aún no hay registros en el padrón.")

    with c_right:
        st.subheader("2. Temas y Actividades Solicitadas")
        st.caption("Refleja qué actividades prefiere la comunidad docente (cada profesor puede elegir varias opciones).")
        if not df.empty:
            int_counts = intereses_series.value_counts().reset_index()
            int_counts.columns = ["Actividad o Tema", "Menciones"]
            fig_int = px.bar(
                int_counts.sort_values("Menciones", ascending=True),
                x="Menciones", y="Actividad o Tema", orientation="h", text="Menciones",
                color_discrete_sequence=[ORO_UNAM]
            )
            fig_int.update_traces(textfont=dict(color=TEXTO_OSCURO, size=14))
            fig_int.update_layout(
                plot_bgcolor=FONDO_CLARO, paper_bgcolor=FONDO_CLARO,
                font=dict(color=TEXTO_OSCURO, size=13),
                xaxis=dict(fixedrange=True, showgrid=True, gridcolor="#CBD5E1", dtick=1, tickfont=dict(color=TEXTO_OSCURO)),
                yaxis=dict(fixedrange=True, tickfont=dict(color=TEXTO_OSCURO)),
                margin=dict(l=0, r=20, t=10, b=0), height=350
            )
            st.plotly_chart(fig_int, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Aquí verás qué líneas de trabajo tienen mayor demanda entre los colegas.")

    st.divider()

    st.subheader("3. Directorio Docente y Filtros de Trabajo")
    f1, f2 = st.columns(2)
    with f1:
        filtro_plantel = st.multiselect(
            "Filtrar por plantel:",
            options=sorted(df["plantel"].unique()) if not df.empty else [],
            placeholder="Selecciona uno o varios planteles..."
        )
    with f2:
        solo_colaboradores = st.checkbox(
            "Ver solo docentes con posgrado dispuestos a proponer mesas o ponencias"
        )

    df_view = df.copy()
    if filtro_plantel:
        df_view = df_view[df_view["plantel"].isin(filtro_plantel)]
    if solo_colaboradores:
        df_view = df_view[df_view.index.isin(colaboradores_activos.index)]

    df_display = df_view[["nombre_grado", "grado", "plantel", "email", "intereses"]].rename(columns={
        "nombre_grado": "Nombre y Grado",
        "grado": "Nivel Detectado",
        "plantel": "Plantel",
        "email": "Correo Electrónico",
        "intereses": "Áreas de Interés"
    })

    st.dataframe(df_display, use_container_width=True, height=260, hide_index=True)

    csv_export = df_display.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Descargar directorio docente (CSV)",
        data=csv_export,
        file_name="directorio_lavoz_academia.csv",
        mime="text/csv"
    )

# ==============================================================================
# PESTAÑA 2: REVISIÓN CURRICULAR · HISTORIA DE LAS DOCTRINAS FILOSÓFICAS (1618)
# ==============================================================================
with tab_hdf:
    with st.expander("📖 Guía de sistematización para la Comisión de Revisión (HDF)", expanded=False):
        st.markdown("""
        Esta pestaña concentra en tiempo real las propuestas recibidas en la **Cédula de Revisión Curricular (Programa 1618)**:
        * **Priorización por Unidad Temática:** Permite ordenar la discusión de la comisión según qué unidades o apartados acumulan más observaciones docentes.
        * **Matriz de Dictamen:** Filtra las propuestas por unidad o tipo de intervención (depuración, bibliografía o didáctica híbrida) y descárgalas en Excel/CSV para documentar las sesiones plenarias.
        """)

    try:
        df_hdf = load_hdf_data(hdf_url)
        st.success(f"Cédula curricular conectada · {len(df_hdf)} propuestas recibidas para Historia de las Doctrinas Filosóficas.")
    except Exception as e:
        st.warning(f"Aún no se detectan respuestas o encabezados en la pestaña curricular (gid={GID_HDF}). Envía una respuesta de prueba en el formulario de HDF y pulsa 'Actualizar registros ahora'.")
        df_hdf = pd.DataFrame(columns=["timestamp", "docente", "unidad", "tipo", "propuesta"])

    total_propuestas = len(df_hdf)
    unidades_intervenidas = df_hdf["unidad"].nunique() if not df_hdf.empty else 0
prop_bibliografia = df_hdf["tipo"].str.contains("bibliográfica", case=False, na=False).sum() if not df_hdf.empty else 0
prop_didactica = df_hdf["tipo"].str.contains("didáctica|híbrida|evaluación", case=False, na=False).sum() if not df_hdf.empty else 0
with tab_hdf:
    with st.expander("📖 Guía de sistematización para la Comisión de Revisión (HDF)", expanded=False):
        st.markdown("""
        Esta pestaña concentra en tiempo real las propuestas recibidas en la **Cédula de Revisión Curricular (Programa 1618)**:
        * **Priorización por Unidad Temática:** Permite ordenar la discusión de la comisión según qué unidades o apartados acumulan más observaciones docentes.
        * **Matriz de Dictamen:** Filtra las propuestas por unidad o tipo de intervención (depuración, bibliografía o didáctica híbrida) y descárgalas en Excel/CSV para documentar las sesiones plenarias.
        """)

    try:
        df_hdf = load_hdf_data(hdf_url)
        st.success(f"Cédula curricular conectada · {len(df_hdf)} propuestas recibidas para Historia de las Doctrinas Filosóficas.")
    except Exception as e:
        st.warning(f"Aún no se detectan respuestas o encabezados en la pestaña curricular (gid={GID_HDF}). Envía una respuesta de prueba en el formulario de HDF y pulsa 'Actualizar registros ahora'.")
        df_hdf = pd.DataFrame(columns=["timestamp", "docente", "unidad", "tipo", "propuesta"])

    total_propuestas = len(df_hdf)
    unidades_intervenidas = df_hdf["unidad"].nunique() if not df_hdf.empty else 0
    prop_bibliografia = df_hdf["tipo"].str.contains("bibliográfica", case=False, na=False).sum() if not df_hdf.empty else 0
    prop_didactica = df_hdf["tipo"].str.contains("didáctica|híbrida|evaluación", case=False, na=False).sum() if not df_hdf.empty else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Propuestas Recibidas", total_propuestas)
    m2.metric("Unidades / Apartados", unidades_intervenidas)
    m3.metric("Actualización Bibliográfica", prop_bibliografia)
    m4.metric("Didáctica Híbrida / Eval.", prop_didactica)

    st.divider()

    g_left, g_right = st.columns([1.2, 1])

    with g_left:
        st.subheader("1. Concentración de Propuestas por Unidad")
        st.caption("Identifica qué unidades del Programa 1618 requieren atención prioritaria en la comisión.")
        if not df_hdf.empty:
            unidad_counts = df_hdf["unidad"].value_counts().reset_index()
            unidad_counts.columns = ["Unidad o Apartado", "Propuestas"]
            fig_unidad = px.bar(
                unidad_counts.sort_values("Propuestas", ascending=True),
                x="Propuestas", y="Unidad o Apartado", orientation="h", text="Propuestas",
                color_discrete_sequence=[AZUL_UNAM]
            )
            fig_unidad.update_traces(textfont=dict(color="#FFFFFF", size=14))
            fig_unidad.update_layout(
                plot_bgcolor=FONDO_CLARO, paper_bgcolor=FONDO_CLARO,
                font=dict(color=TEXTO_OSCURO, size=13),
                xaxis=dict(fixedrange=True, showgrid=True, gridcolor="#CBD5E1", dtick=1, tickfont=dict(color=TEXTO_OSCURO)),
                yaxis=dict(fixedrange=True, tickfont=dict(color=TEXTO_OSCURO)),
                margin=dict(l=0, r=20, t=10, b=0), height=350
            )
            st.plotly_chart(fig_unidad, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("En cuanto ingrese la primera propuesta en el formulario de HDF aparecerá aquí la distribución por unidad.")

    with g_right:
        st.subheader("2. Tipo de Intervención Sugerida")
        st.caption("Clasifica los aportes entre recorte de contenidos, bibliografía y estrategias didácticas.")
        if not df_hdf.empty:
            tipos_series = df_hdf["tipo"].str.split(", ").explode()
            tipo_counts = tipos_series.value_counts().reset_index()
            tipo_counts.columns = ["Tipo de Intervención", "Menciones"]
            fig_tipo = px.bar(
                tipo_counts.sort_values("Menciones", ascending=True),
                x="Menciones", y="Tipo de Intervención", orientation="h", text="Menciones",
                color_discrete_sequence=[ORO_UNAM]
            )
            fig_tipo.update_traces(textfont=dict(color=TEXTO_OSCURO, size=14))
            fig_tipo.update_layout(
                plot_bgcolor=FONDO_CLARO, paper_bgcolor=FONDO_CLARO,
                font=dict(color=TEXTO_OSCURO, size=13),
                xaxis=dict(fixedrange=True, showgrid=True, gridcolor="#CBD5E1", dtick=1, tickfont=dict(color=TEXTO_OSCURO)),
                yaxis=dict(fixedrange=True, tickfont=dict(color=TEXTO_OSCURO)),
                margin=dict(l=0, r=20, t=10, b=0), height=350
            )
            st.plotly_chart(fig_tipo, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Aquí verás qué tipo de reformas propone mayoritariamente el profesorado.")

    st.divider()

    st.subheader("3. Matriz de Propuestas Curriculares (Para Dictamen)")
    st.caption("Filtra por unidad temática o tipo de ajuste y descarga el concentrado para las sesiones de trabajo.")

    hf1, hf2 = st.columns(2)
    with hf1:
        filtro_unidad = st.multiselect(
            "Filtrar por unidad temática:",
            options=sorted(df_hdf["unidad"].unique()) if not df_hdf.empty else [],
            placeholder="Todas las unidades..."
        )
    with hf2:
        filtro_tipo = st.multiselect(
            "Filtrar por tipo de intervención:",
            options=sorted(df_hdf["tipo"].str.split(", ").explode().unique()) if not df_hdf.empty else [],
            placeholder="Todos los tipos..."
        )

    df_hdf_view = df_hdf.copy()
    if filtro_unidad:
        df_hdf_view = df_hdf_view[df_hdf_view["unidad"].isin(filtro_unidad)]
    if filtro_tipo:
        patron_tipo = "|".join([re.escape(t) for t in filtro_tipo])
        df_hdf_view = df_hdf_view[df_hdf_view["tipo"].str.contains(patron_tipo, na=False)]

    df_hdf_display = df_hdf_view[["unidad", "tipo", "propuesta", "docente"]].rename(columns={
        "unidad": "Unidad / Apartado",
        "tipo": "Tipo de Intervención",
        "propuesta": "Propuesta Concreta",
        "docente": "Docente y Plantel"
    })

    st.dataframe(df_hdf_display, use_container_width=True, height=300, hide_index=True)

    csv_hdf = df_hdf_display.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Descargar matriz curricular HDF (CSV)",
        data=csv_hdf,
        file_name="matriz_revision_hdf_1618.csv",
        mime="text/csv"
    )
