import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
import time
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
 
# =============================================================
#  CONFIGURACIÓN DE LA BASE DE DATOS
# =============================================================
HOST     = "localhost"
USUARIO  = "root"
BASE     = "healthcare_olap"
 
def conectar():
    try:
        conn = mysql.connector.connect(host=HOST, user=USUARIO, database=BASE)
        return conn
    except Exception as e:
        messagebox.showerror("Error", str(e))
        return None
 
def ejecutar_query(sql):
    conn = conectar()
    if conn is None:
        return [], []
    cursor = conn.cursor()
    cursor.execute(sql)
    columnas = [col[0] for col in cursor.description]
    filas    = cursor.fetchall()
    conn.close()
    return columnas, filas
 
# =============================================================
#  CONSULTAS FIJAS
# =============================================================
CONSULTAS = [
    (
        "C1 - Género en Neurología",
        "SELECT dp.genero, COUNT(*) AS total_visitas"
        " FROM hechos_visitas hv"
        " JOIN dim_pacientes dp ON dp.id_paciente = hv.id_paciente"
        " JOIN dim_depa dd ON dd.id_depa = hv.id_depa"
        " WHERE dd.nom_depa = 'Neurology'"
        " GROUP BY dp.genero ORDER BY total_visitas DESC;"
    ),
    (
        "C2 - Edad en Emergencias",
        "SELECT dp.grupo_edad, COUNT(*) AS total_visitas"
        " FROM hechos_visitas hv"
        " JOIN dim_pacientes dp ON dp.id_paciente = hv.id_paciente"
        " JOIN dim_trata dt ON dt.id_trata = hv.id_trata"
        " WHERE dt.tipo_visita = 'Emergency'"
        " GROUP BY dp.grupo_edad ORDER BY total_visitas ASC;"
    ),
    (
        "C3 - Ingresos abril 2022",
        "SELECT dd.nom_depa, ROUND(SUM(hv.ct), 2) AS ingresos"
        " FROM hechos_visitas hv"
        " JOIN dim_depa dd ON dd.id_depa = hv.id_depa"
        " JOIN dim_tiempo dt ON dt.id_tiempo = hv.id_tiempo"
        " WHERE dt.mes = 4 AND dt.anio = 2022"
        " GROUP BY dd.nom_depa ORDER BY ingresos DESC;"
    ),
    (
        "C4 - Estancia 1a semana 2022",
        "SELECT dd.nom_depa, ROUND(AVG(hv.dur_estancia), 2) AS prom_dias"
        " FROM hechos_visitas hv"
        " JOIN dim_depa dd ON dd.id_depa = hv.id_depa"
        " JOIN dim_tiempo dt ON dt.id_tiempo = hv.id_tiempo"
        " WHERE dt.fecha_visita BETWEEN '2022-01-01' AND '2022-01-07'"
        " GROUP BY dd.nom_depa ORDER BY prom_dias ASC;"
    ),
    (
        "C5 - Visitas por región Q1",
        "SELECT dr.region, COUNT(*) AS total_visitas"
        " FROM hechos_visitas hv"
        " JOIN dim_region dr ON dr.id_region = hv.id_region"
        " JOIN dim_tiempo dt ON dt.id_tiempo = hv.id_tiempo"
        " WHERE dt.fecha_visita BETWEEN '2022-01-01' AND '2022-03-31'"
        " GROUP BY dr.region ORDER BY total_visitas DESC;"
    ),
]
 
# =============================================================
#  OPCIONES PARA LA CONSULTA DINÁMICA
# =============================================================
OPCIONES_VER    = ["Género", "Rango de edad", "Departamento", "Región"]
OPCIONES_ORDEN  = ["Mayor primero", "Menor primero"]
OPCIONES_METRICA= ["Número de visitas", "Promedio de estancia", "Ingreso total"]
OPCIONES_MES    = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio"]
OPCIONES_LIMITE = ["5", "10", "20", "50"]
 
# Qué columna SQL corresponde a cada opción
COL_VER = {
    "Género":       "dp.genero",
    "Rango de edad":"dp.grupo_edad",
    "Departamento": "dd.nom_depa",
    "Región":       "dr.region",
}
COL_METRICA = {
    "Número de visitas":   ("COUNT(*)",                   "total"),
    "Promedio de estancia":("ROUND(AVG(hv.dur_estancia),2)", "promedio"),
    "Ingreso total":       ("ROUND(SUM(hv.ct),2)",        "ingreso"),
}
 
def construir_sql_dinamico(ver, orden, metrica, mes, limite):
    col_grupo  = COL_VER[ver]
    expr, alias = COL_METRICA[metrica]
    num_mes    = OPCIONES_MES.index(mes) + 1
    direccion  = "DESC" if orden == "Mayor primero" else "ASC"
 
    sql = (
        f"SELECT {col_grupo} AS categoria, {expr} AS {alias}\n"
        f"FROM hechos_visitas hv\n"
        f"  JOIN dim_pacientes dp  ON hv.id_paciente = dp.id_paciente\n"
        f"  JOIN dim_tiempo    dti ON hv.id_tiempo   = dti.id_tiempo\n"
        f"  JOIN dim_region    dr  ON hv.id_region   = dr.id_region\n"
        f"  JOIN dim_trata     dt  ON hv.id_trata    = dt.id_trata\n"
        f"  JOIN dim_depa      dd  ON hv.id_depa     = dd.id_depa\n"
        f"WHERE dti.anio = 2022 AND dti.mes = {num_mes}\n"
        f"GROUP BY {col_grupo}\n"
        f"ORDER BY {alias} {direccion}\n"
        f"LIMIT {limite};"
    )
    return sql
 
# =============================================================
#  FUNCIONES PARA MOSTRAR TABLA Y GRÁFICA
# =============================================================
def limpiar_frame(frame):
    for widget in frame.winfo_children():
        widget.destroy()
 
def mostrar_tabla(frame, columnas, filas):
    # Encabezado con número de resultados
    tk.Label(frame, text=f"Se encontraron {len(filas)} resultados:",
             font=("Arial", 10)).pack(anchor="w", padx=10, pady=(10, 2))
 
    # Tabla (Treeview)
    tabla = ttk.Treeview(frame, columns=columnas, show="headings",
                         height=min(len(filas), 10))
    for col in columnas:
        tabla.heading(col, text=col)
        tabla.column(col, width=150)
    for fila in filas:
        tabla.insert("", "end", values=fila)
 
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=scroll.set)
 
    tabla.pack(side="left", fill="x", expand=True, padx=(10, 0), pady=5)
    scroll.pack(side="left", fill="y", pady=5)
 
def mostrar_grafica(frame, columnas, filas, titulo):
    # Sacar etiquetas y valores numéricos
    etiquetas = [str(f[0]) for f in filas]
    try:
        valores = [float(f[1]) for f in filas]
    except (ValueError, TypeError, IndexError):
        return  # no hay datos numéricos, no graficar
 
    # Crear la gráfica
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(etiquetas, valores, color="#5B8DB8")
    ax.set_title(titulo, fontsize=10)
    ax.set_ylabel(columnas[1] if len(columnas) > 1 else "")
 
    # Rotar etiquetas si son muchas
    if len(etiquetas) > 3:
        plt.xticks(rotation=20, ha="right")
 
    plt.tight_layout()
 
    # Insertar en la ventana tkinter
    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="x", padx=10, pady=10)
 
# =============================================================
#  VENTANA PRINCIPAL
# =============================================================
ventana = tk.Tk()
ventana.title("Hospital — Sistema de Consultas")
ventana.geometry("950x650")
 
# ── Título arriba ──────────────────────────────────────────
tk.Label(ventana, text="Sistema de Gestión Hospitalaria",
         font=("Arial", 14, "bold")).pack(pady=(14, 2))
tk.Label(ventana, text="TecNM / ITI",
         font=("Arial", 10), fg="gray").pack()
ttk.Separator(ventana, orient="horizontal").pack(fill="x", pady=8)
 
# ── Pestañas ───────────────────────────────────────────────
tabs = ttk.Notebook(ventana)
tabs.pack(fill="both", expand=True, padx=10, pady=5)
 
tab_inicio   = tk.Frame(tabs)
tab_fijas    = tk.Frame(tabs)
tab_dinamica = tk.Frame(tabs)
 
tabs.add(tab_inicio,   text="  Inicio  ")
tabs.add(tab_fijas,    text="  Consultas Fijas  ")
tabs.add(tab_dinamica, text="  Consulta Dinámica  ")
 
# =============================================================
#  PESTAÑA: INICIO
# =============================================================
tk.Label(tab_inicio,
         text="Bienvenido al sistema de consultas hospitalarias.",
         font=("Arial", 12, "bold")).pack(pady=(30, 10))
 
tk.Label(tab_inicio,
         text=(
             "• Consultas Fijas: ejecuta 5 consultas ya preparadas.\n\n"
             "• Consulta Dinámica: elige qué quieres ver y el sistema\n"
             "  genera la consulta SQL automáticamente."
         ),
         font=("Arial", 11), justify="left").pack(pady=10)
 
tk.Button(tab_inicio, text="Ir a Consultas Fijas →",
          font=("Arial", 10),
          command=lambda: tabs.select(tab_fijas)).pack(pady=6)
 
tk.Button(tab_inicio, text="Ir a Consulta Dinámica →",
          font=("Arial", 10),
          command=lambda: tabs.select(tab_dinamica)).pack(pady=6)
 
# =============================================================
#  PESTAÑA: CONSULTAS FIJAS
# =============================================================
# Panel izquierdo: botones de consulta
panel_izq = tk.Frame(tab_fijas, width=220, relief="groove", bd=1)
panel_izq.pack(side="left", fill="y", padx=(8, 0), pady=8)
panel_izq.pack_propagate(False)
 
tk.Label(panel_izq, text="Elige una consulta:",
         font=("Arial", 10, "bold")).pack(pady=(10, 6))
 
# Panel derecho: resultados
panel_der = tk.Frame(tab_fijas)
panel_der.pack(side="left", fill="both", expand=True, padx=8, pady=8)
 
etiqueta_estado = tk.Label(panel_der, text="← Selecciona una consulta",
                            font=("Arial", 10), fg="gray")
etiqueta_estado.pack(pady=20)
 
def ejecutar_fija(nombre, sql):
    limpiar_frame(panel_der)
    etiqueta_estado.pack_forget()
 
    columnas, filas = ejecutar_query(sql)
    if not columnas:
        tk.Label(panel_der, text="Sin resultados.", fg="gray").pack(pady=20)
        return
 
    mostrar_tabla(panel_der, columnas, filas)
    ttk.Separator(panel_der, orient="horizontal").pack(fill="x", padx=10, pady=4)
    mostrar_grafica(panel_der, columnas, filas, titulo=nombre)
 
for nombre, sql in CONSULTAS:
    tk.Button(panel_izq,
              text=nombre,
              font=("Arial", 9),
              anchor="w",
              width=24,
              relief="flat",
              cursor="hand2",
              command=lambda n=nombre, s=sql: ejecutar_fija(n, s)
              ).pack(fill="x", padx=8, pady=3)
 
# =============================================================
#  PESTAÑA: CONSULTA DINÁMICA
# =============================================================
# ── Controles ──
frame_controles = tk.LabelFrame(tab_dinamica, text="Arma tu consulta",
                                 font=("Arial", 10, "bold"), padx=10, pady=10)
frame_controles.pack(fill="x", padx=12, pady=10)
 
# Fila 1
fila1 = tk.Frame(frame_controles)
fila1.pack(anchor="w", pady=4)
 
tk.Label(fila1, text="Quiero ver:", font=("Arial", 10)).pack(side="left")
combo_ver = ttk.Combobox(fila1, values=OPCIONES_VER, width=16, state="readonly")
combo_ver.current(0)
combo_ver.pack(side="left", padx=6)
 
tk.Label(fila1, text="ordenado por:", font=("Arial", 10)).pack(side="left")
combo_orden = ttk.Combobox(fila1, values=OPCIONES_ORDEN, width=14, state="readonly")
combo_orden.current(0)
combo_orden.pack(side="left", padx=6)
 
# Fila 2
fila2 = tk.Frame(frame_controles)
fila2.pack(anchor="w", pady=4)
 
tk.Label(fila2, text="Métrica:", font=("Arial", 10)).pack(side="left")
combo_metrica = ttk.Combobox(fila2, values=OPCIONES_METRICA, width=22, state="readonly")
combo_metrica.current(0)
combo_metrica.pack(side="left", padx=6)
 
tk.Label(fila2, text="Mes:", font=("Arial", 10)).pack(side="left")
combo_mes = ttk.Combobox(fila2, values=OPCIONES_MES, width=10, state="readonly")
combo_mes.current(0)
combo_mes.pack(side="left", padx=6)
 
tk.Label(fila2, text="Límite:", font=("Arial", 10)).pack(side="left")
combo_limite = ttk.Combobox(fila2, values=OPCIONES_LIMITE, width=5, state="readonly")
combo_limite.current(1)
combo_limite.pack(side="left", padx=6)
 
# Vista previa del SQL
tk.Label(frame_controles, text="SQL que se ejecutará:",
         font=("Arial", 9), fg="gray").pack(anchor="w", pady=(8, 2))
 
caja_sql = tk.Text(frame_controles, height=6, font=("Courier New", 9),
                   bg="#F0F0F0", state="disabled")
caja_sql.pack(fill="x")
 
def actualizar_preview(*args):
    sql = construir_sql_dinamico(
        combo_ver.get(), combo_orden.get(), combo_metrica.get(),
        combo_mes.get(), combo_limite.get()
    )
    caja_sql.config(state="normal")
    caja_sql.delete("1.0", "end")
    caja_sql.insert("1.0", sql)
    caja_sql.config(state="disabled")
 
# Actualizar preview cuando cambia cualquier combo
for combo in [combo_ver, combo_orden, combo_metrica, combo_mes, combo_limite]:
    combo.bind("<<ComboboxSelected>>", actualizar_preview)
 
actualizar_preview()  # mostrar al arrancar
 
# ── Botón ejecutar ──
frame_resultados_din = tk.Frame(tab_dinamica)
frame_resultados_din.pack(fill="both", expand=True, padx=12, pady=(0, 10))
 
def ejecutar_dinamica():
    limpiar_frame(frame_resultados_din)
    sql = construir_sql_dinamico(
        combo_ver.get(), combo_orden.get(), combo_metrica.get(),
        combo_mes.get(), combo_limite.get()
    )
    columnas, filas = ejecutar_query(sql)
    if not columnas:
        tk.Label(frame_resultados_din, text="Sin resultados.", fg="gray").pack(pady=10)
        return
 
    titulo = f"{combo_metrica.get()} por {combo_ver.get()} — {combo_mes.get()} 2022"
    mostrar_tabla(frame_resultados_din, columnas, filas)
    ttk.Separator(frame_resultados_din, orient="horizontal").pack(fill="x", padx=10, pady=4)
    mostrar_grafica(frame_resultados_din, columnas, filas, titulo=titulo)
 
tk.Button(frame_controles, text="▶  Ejecutar consulta",
          font=("Arial", 10, "bold"),
          bg="#3A6EA5", fg="white",
          relief="flat", padx=14, pady=6, cursor="hand2",
          activebackground="#2A5A8A",
          command=ejecutar_dinamica).pack(anchor="w", pady=(8, 0))
 
# =============================================================
#  ARRANCAR LA APP
# =============================================================
ventana.mainloop()
 