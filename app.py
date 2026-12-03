import streamlit as st
import pandas as pd
import plotly.express as px
import re

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Panel Docente | La Voz de la Academia",
    page_icon="🏛️",
    layout="wide"
)

AZUL_UNAM = "#002B7A"
ORO_UNAM = "#D59F0F"
FONDO_CLARO = "#FFFFFF"
FONDO_TARJETA = "#F8FAFC"

# --- ESTILOS INSTITUCIONALES (FONDO BLANCO Y COLORES UNAM) ---
st.markdown(f"""
    <style>
    /* Forzar fondo blanco limpio en toda la aplicación */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        background-color: {FONDO_CLARO} !important;
        color: #1E293B !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {FONDO_TARJETA} !important;
        border-right: 1px solid #E2E8F0;
    }}
    /* Encabezados institucionales */
    .titulo-principal {{
        color: {AZUL_UNAM};
        font-weight: 800;
        font-size: 2.1rem;
        margin-bottom: 0.2rem;
        border-bottom: 3px solid {ORO_UNAM};
        padding-bottom: 0.4rem;
    }}
    .subtitulo {{
        color: #475569;
        font-size: 1.05rem;
        margin-top: 0.5rem;
        margin-bottom: 1.2rem;
    }}
    /* Tarjetas de indicadores */
    div[data-testid="stMetric"] {{
        background-color: {FONDO_TARJETA};
        border: 1px solid #E2E8F0;
        border-left: 5px solid {AZUL_UNAM};
        padding: 1rem;
        border-radius: 6px;
    }}
    div[data-testid="stMetricValue"] {{
        color: {AZUL_UNAM} !important;
        font-weight: 700;
    }}
    div[data-testid="stMetricLabel"] {{
        color: #334155 !important;
        font-weight: 600;
    }}
    /* Subtítulos de sección */
    h2, h3 {{
        color: {AZUL_UNAM} !important;
    }}
    </style>
""", unsafe_allow_html=True)

# --- ENCABEZADO ---
st.markdown('<div class="titulo-principal">La Voz de la Academia — Seguimiento de la Red Docente</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitulo">Mapa de participación por plantel e intereses académicos del Colegio de Filosofía</div>', unsafe_allow_html=True)

# --- GUÍA DE USO INTEGRADA PARA OPERACIÓN COMPARTIDA ---
with st.expander("📖 ¿Cómo leer y usar este tablero? (Guía rápida)", expanded=False):
    st.markdown("""
    Este panel reúne automáticamente las respuestas del formulario publicado en nuestro sitio web y las organiza para facilitar la toma de decisiones académicas:
    * **Indicadores superiores:** Muestran cuántos profesores se han sumado en total, en cuántos planteles tenemos presencia y qué porcentaje busca actualización o desea participar activamente en mesas y propuestas de programas.
    * **Gráficas centrales:** Permiten ver de un vistazo en qué planteles hay mayor participación (izquierda) y qué temas o actividades solicita más el profesorado (derecha).
    * **Directorio y filtros inferiores:** Sirven para ubicar rápidamente a colegas de un plantel específico o con posgrado dispuesto a colaborar, y descargar sus correos en una lista de Excel/CSV para invitarlos a seminarios o mesas de trabajo.
    """)

# --- CAPA DE LECTURA Y LIMPIEZA DE DATOS ---
@st.cache_data(ttl=180)
def load_and_clean_data(sheet_csv_url: str) -> pd.DataFrame:
    df = pd.read_csv(sheet_csv_url)
    df.columns = ["timestamp", "email", "nombre_grado", "plantel", "intereses"]
    
    df["timestamp"] = pd.to_datetime(df["timestamp"], dayfirst=True, errors="coerce")
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    # Si un profesor llena el formulario dos veces, conserva su registro más reciente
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
    df["intereses"] = df["intereses"].fillna("Sin especificar")
    return df

# --- BARRA LATERAL ---
with st.sidebar:
    st.markdown(f"<h3 style='color:{AZUL_UNAM};'>Opciones del Panel</h3>", unsafe_allow_html=True)
    default_url = st.secrets.get("SHEET_URL", "") if hasattr(st, "secrets") else ""
    sheet_url = st.text_input(
        "Enlace de la hoja de respuestas",
        value=default_url,
        type="password",
        help="Conectado automáticamente a las respuestas del formulario."
    )
    if st.button("🔄 Actualizar registros ahora", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.caption("Los datos se actualizan automáticamente cada 3 minutos conforme los docentes llenan el formulario en la página.")

# --- CARGA DE DATOS ---
if sheet_url:
    try:
        df = load_and_clean_data(sheet_url)
        st.success(f"Base conectada correctamente · {len(df)} profesores registrados hasta el momento.")
    except Exception as e:
        st.error(f"No se pudo leer la hoja de respuestas. Verifica que esté compartida como lector. Detalle: {e}")
        st.stop()
else:
    st.warning("No se detectó el enlace de la hoja de respuestas en la configuración.")
    st.stop()

# --- CÁLCULO DE INDICADORES ---
total_docentes = len(df)
planteles_activos = df["plantel"].nunique()
intereses_series = df["intereses"].str.split(", ").explode()

demanda_act = df["intereses"].str.contains("Filosofía de la Técnica|actualización", na=False).sum()
ida_pct = (demanda_act / total_docentes * 100) if total_docentes > 0 else 0

colaboradores_activos = df[
    (df["grado"].isin(["Doctorado", "Maestría"])) &
    (df["intereses"].str.contains("Proponer ponencia", na=False))
]

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Profesores Registrados",
    total_docentes,
    help="Total de docentes inscritos en la red (sin contar registros duplicados del mismo correo)."
)
col2.metric(
    "Planteles Participantes",
    f"{planteles_activos} de 12",
    help="Número de planteles de ENP, CCH o Facultad que ya tienen al menos un profesor registrado."
)
col3.metric(
    "Interés en Actualización e IA",
    f"{ida_pct:.1f}%",
    help="Porcentaje de docentes que solicitan cursos de actualización o temas de Filosofía de la Técnica e IA."
)
col4.metric(
    "Docentes para Mesas y Programas",
    len(colaboradores_activos),
    help="Profesores con Maestría o Doctorado dispuestos a proponer ponencias, reseñas o mesas de trabajo."
)

st.divider()

# --- GRÁFICAS ---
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
        fig_plantel.update_layout(
            plot_bgcolor=FONDO_CLARO,
            paper_bgcolor=FONDO_CLARO,
            font=dict(color="#1E293B"),
            margin=dict(l=0, r=20, t=10, b=0),
            height=350
        )
        fig_plantel.update_xaxes(showgrid=True, gridcolor="#E2E8F0", dtick=1)
        st.plotly_chart(fig_plantel, use_container_width=True)
    else:
        st.info("Aún no hay registros. En cuanto se llene el primer formulario aparecerán aquí las barras por plantel.")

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
        fig_int.update_layout(
            plot_bgcolor=FONDO_CLARO,
            paper_bgcolor=FONDO_CLARO,
            font=dict(color="#1E293B"),
            margin=dict(l=0, r=20, t=10, b=0),
            height=350
        )
        fig_int.update_xaxes(showgrid=True, gridcolor="#E2E8F0", dtick=1)
        st.plotly_chart(fig_int, use_container_width=True)
    else:
        st.info("Aquí verás qué líneas de trabajo tienen mayor demanda entre los colegas.")

st.divider()

# --- DIRECTORIO OPERATIVO ---
st.subheader("3. Directorio Docente y Filtros de Trabajo")
st.caption("Usa los filtros para localizar profesores de un plantel específico o descargar una lista de contactos para invitaciones.")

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

st.dataframe(
    df_display,
    use_container_width=True,
    height=260,
    hide_index=True
)

csv_export = df_display.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="📥 Descargar esta lista para Excel (CSV)",
    data=csv_export,
    file_name="directorio_lavoz_academia.csv",
    mime="text/csv"
)
