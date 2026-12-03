import streamlit as st
import pandas as pd
import plotly.express as px
import re

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Consola de Inteligencia | La Voz de la Academia",
    page_icon="🏛️",
    layout="wide"
)

AZUL_UNAM = "#002B7A"
ORO_UNAM = "#D59F0F"

st.markdown(f"""
    <style>
    .main-header {{ color: {AZUL_UNAM}; font-weight: 800; font-size: 2rem; margin-bottom: 0; }}
    .sub-header {{ color: #4A5568; font-size: 1rem; margin-bottom: 1.5rem; }}
    div[data-testid="stMetricValue"] {{ color: {AZUL_UNAM}; }}
    </style>
""", unsafe_allow_html=True)

st.markdown('<p class="main-header">La Voz de la Academia — Consola de Inteligencia Curricular</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Trazabilidad territorial, demanda docente y cuadros de diseño por plantel (Colegio de Filosofía)</p>', unsafe_allow_html=True)

# --- CAPA DE INGESTA Y ETL ---
@st.cache_data(ttl=180)
def load_and_clean_data(sheet_csv_url: str) -> pd.DataFrame:
    df = pd.read_csv(sheet_csv_url)
    df.columns = ["timestamp", "email", "nombre_grado", "plantel", "intereses"]
    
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
    df["intereses"] = df["intereses"].fillna("Sin especificar")
    return df

# --- SIDEBAR DE CONTROL ---
with st.sidebar:
    st.header("Conexión de Sensores")
    default_url = st.secrets.get("SHEET_URL", "") if hasattr(st, "secrets") else ""
    sheet_url = st.text_input(
        "URL CSV de Google Sheets",
        value=default_url,
        type="password"
    )
    meta_planteles = st.number_input("Meta operativa por plantel", min_value=1, value=10)
    if st.button("Forzar actualización de datos"):
        st.cache_data.clear()
    st.divider()
    st.caption("Pipeline: Google Forms → Sheets → Pandas ETL → Streamlit")

# --- CARGA DE DATOS (EN VIVO O CALIBRACIÓN) ---
if sheet_url:
    try:
        df = load_and_clean_data(sheet_url)
        st.success(f"Conectado en vivo · {len(df)} nodos docentes únicos procesados.")
    except Exception as e:
        st.error(f"Error al leer la hoja de cálculo. Verifica que el enlace sea público en modo Lector. Detalle: {e}")
        st.stop()
else:
    st.info("Modo de calibración activo. Pega la URL CSV de tu Google Sheet en la barra lateral para conectar los registros reales.")
    df = pd.DataFrame({
        "timestamp": pd.date_range("2026-12-02 10:00", periods=10, freq="4h"),
        "email": [f"docente{i}@unam.mx" for i in range(1, 11)],
        "nombre_grado": [
            "Dra. María de Lourdes Solís", "Mtra. Tania Mora", "Dr. Fernando Aurelio López",
            "Lic. Carlos Mendoza", "Mtro. Javier Ruiz", "Dra. Elena Gómez",
            "Mtra. Sofía Torres", "Lic. Andrés Silva", "Mtro. Ricardo Soto", "Dra. Patricia Vega"
        ],
        "plantel": [
            'ENP 8 "Miguel E. Schulz"', 'ENP 3 "Justo Sierra"', 'ENP 9 "Pedro de Alba"',
            'ENP 5 "José Vasconcelos"', 'ENP 8 "Miguel E. Schulz"', 'Facultad de Filosofía y Letras',
            'ENP 5 "José Vasconcelos"', 'ENP 9 "Pedro de Alba"', 'ENP 6 "Antonio Caso"', 'ENP 3 "Justo Sierra"'
        ],
        "intereses": [
            "Vinculación en Filosofía de la Técnica, Ética e Inteligencia Artificial, Proponer ponencia, mesa o reseña para Agenda Académica",
            "Asistencia a cursos y seminarios de actualización, Proponer ponencia, mesa o reseña para Agenda Académica",
            "Asistencia a cursos y seminarios de actualización, Recibir cuadernos de trabajo y lecturas mensuales",
            "Vinculación en Filosofía de la Técnica, Ética e Inteligencia Artificial",
            "Asistencia a cursos y seminarios de actualización, Vinculación en Filosofía de la Técnica, Ética e Inteligencia Artificial",
            "Proponer ponencia, mesa o reseña para Agenda Académica, Vinculación en Filosofía de la Técnica, Ética e Inteligencia Artificial",
            "Asistencia a cursos y seminarios de actualización",
            "Recibir cuadernos de trabajo y lecturas mensuales",
            "Vinculación en Filosofía de la Técnica, Ética e Inteligencia Artificial",
            "Proponer ponencia, mesa o reseña para Agenda Académica"
        ]
    })
    df["grado"] = df["nombre_grado"].apply(
        lambda t: "Doctorado" if "Dr" in t else ("Maestría" if "Mtr" in t else "Licenciatura")
    )

# --- CÁLCULO DE KPIs DE CAPTURA CURRICULAR ---
total_nodos = len(df)
planteles_activos = df["plantel"].nunique()
intereses_series = df["intereses"].str.split(", ").explode()

# Índice de Demanda de Actualización (IDA): IA/Técnica o Cursos
demanda_act = df["intereses"].str.contains("Filosofía de la Técnica|actualización", na=False).sum()
ida_pct = (demanda_act / total_nodos * 100) if total_nodos > 0 else 0

# Banco de Cuadros de Diseño (BCD): Posgrado + disposición a proponer ponencia/mesa
cuadros_diseno = df[
    (df["grado"].isin(["Doctorado", "Maestría"])) &
    (df["intereses"].str.contains("Proponer ponencia", na=False))
]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Nodos Docentes Únicos", total_nodos)
col2.metric("Representatividad (RIP)", f"{planteles_activos} / 12 planteles")
col3.metric("Demanda Actualización (IDA)", f"{ida_pct:.1f}%")
col4.metric("Cuadros de Diseño (BCD)", len(cuadros_diseno), help="Docentes con Maestría/Doctorado dispuestos a redactar o proponer mesas")

st.divider()

# --- VISUALIZACIONES ---
c_left, c_right = st.columns([1.15, 1])

with c_left:
    st.subheader("1. Densidad Territorial por Plantel")
    plantel_counts = df["plantel"].value_counts().reset_index()
    plantel_counts.columns = ["Plantel", "Docentes"]
    fig_plantel = px.bar(
        plantel_counts.sort_values("Docentes", ascending=True),
        x="Docentes", y="Plantel", orientation="h", text="Docentes",
        color_discrete_sequence=[AZUL_UNAM]
    )
    fig_plantel.update_layout(margin=dict(l=0, r=20, t=10, b=0), height=360)
    st.plotly_chart(fig_plantel, use_container_width=True)

with c_right:
    st.subheader("2. Demanda Temática (Multiselección)")
    int_counts = intereses_series.value_counts().reset_index()
    int_counts.columns = ["Línea de Acción", "Menciones"]
    fig_int = px.bar(
        int_counts.sort_values("Menciones", ascending=True),
        x="Menciones", y="Línea de Acción", orientation="h", text="Menciones",
        color_discrete_sequence=[ORO_UNAM]
    )
    fig_int.update_layout(margin=dict(l=0, r=20, t=10, b=0), height=360)
    st.plotly_chart(fig_int, use_container_width=True)

st.divider()

# --- TABLA OPERATIVA Y EXPORTACIÓN PARA COMISIONES ---
st.subheader("3. Matriz Operativa y Banco de Cuadros de Diseño")
f1, f2 = st.columns(2)
with f1:
    filtro_plantel = st.multiselect("Filtrar por Plantel:", options=sorted(df["plantel"].unique()))
with f2:
    solo_cuadros = st.checkbox("Mostrar solo Cuadros de Diseño Curricular (Posgrado + Producción)")

df_view = df.copy()
if filtro_plantel:
    df_view = df_view[df_view["plantel"].isin(filtro_plantel)]
if solo_cuadros:
    df_view = df_view[df_view.index.isin(cuadros_diseno.index)]

st.dataframe(
    df_view[["nombre_grado", "grado", "plantel", "email", "intereses"]],
    use_container_width=True,
    height=260,
    hide_index=True
)

csv_export = df_view.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Descargar padrón filtrado (CSV)",
    data=csv_export,
    file_name="padron_lavoz_academia.csv",
    mime="text/csv"
)
