
from pathlib import Path
import shutil

carpeta = Path("dashboard/templates/dashboard")

archivos = [
    "inicio.html",
    "cursos.html",
    "capacitaciones.html"
]

# Crear respaldos antes de modificar
for nombre in archivos:
    archivo = carpeta / nombre
    shutil.copy2(archivo, carpeta / (nombre + ".respaldo"))
    print(f"Respaldo creado: {nombre}")

# ---------- PANEL PRINCIPAL ----------
archivo = carpeta / "inicio.html"
html = archivo.read_text(encoding="utf-8")

html = html.replace(
    '<a class="menu-item" href="{% url \'empleados\' %}">👥 &nbsp; Empleados</a>',
    '<a class="menu-item" href="{% url \'empleados\' %}">Empleados</a>'
)

html = html.replace(
    '<div class="menu-item">📚 &nbsp; Cursos</div>',
    '<a class="menu-item" href="{% url \'cursos\' %}">Cursos</a>'
)

html = html.replace(
    '<div class="menu-item">📝 &nbsp; Capacitaciones</div>',
    ''
)

html = html.replace(
    '<div class="menu-item">✓ &nbsp; Evaluaciones</div>',
    '<div class="menu-item">Evaluaciones</div>'
)

html = html.replace(
    '<div class="menu-item">⚙ &nbsp; Configuración</div>',
    '<div class="menu-item">Configuración</div>'
)

# Quitar iconos decorativos de las tarjetas
import re
html = re.sub(
    r'\s*<div class="card-icon">.*?</div>',
    '',
    html
)

archivo.write_text(html, encoding="utf-8")
print("Panel principal actualizado.")

# ---------- CURSOS ----------
archivo = carpeta / "cursos.html"
html = archivo.read_text(encoding="utf-8")

html = html.replace(
    '<a class="menu-item" href="{% url \'empleados\' %}">👥 &nbsp; Empleados</a>',
    '<a class="menu-item" href="{% url \'empleados\' %}">Empleados</a>'
)

html = html.replace(
    '<a class="menu-item active" href="{% url \'cursos\' %}">📚 &nbsp; Cursos</a>',
    '<a class="menu-item active" href="{% url \'cursos\' %}">Cursos</a>'
)

html = html.replace(
    '<div class="menu-item">📝 &nbsp; Capacitaciones</div>',
    ''
)

html = html.replace(
    '<div class="menu-item">✓ &nbsp; Evaluaciones</div>',
    '<div class="menu-item">Evaluaciones</div>'
)

html = html.replace(
    '<div class="menu-item">⚙ &nbsp; Configuración</div>',
    '<div class="menu-item">Configuración</div>'
)

# Agregar acceso a capacitaciones después del encabezado
marcador = """        <section class="stats">"""

boton = """        <section class="panel">
            <h2>Administración de capacitación</h2>
            <p style="color:#8491a3; margin-bottom:16px;">
                Consulta y actualiza las asignaciones y el avance
                de capacitación de los empleados.
            </p>
            <a href="{% url 'capacitaciones' %}"
               class="btn btn-primary">
                Gestión de capacitaciones
            </a>
        </section>

"""

if "Gestión de capacitaciones</a>" not in html:
    if marcador not in html:
        raise ValueError("No se encontró la sección de estadísticas en cursos.html")
    html = html.replace(marcador, boton + marcador, 1)

archivo.write_text(html, encoding="utf-8")
print("Página de cursos actualizada.")

# ---------- CAPACITACIONES ----------
archivo = carpeta / "capacitaciones.html"
html = archivo.read_text(encoding="utf-8")

inicio = html.find('    <aside class="sidebar">')
fin = html.find('    </aside>', inicio)

if inicio == -1 or fin == -1:
    raise ValueError("No se encontró el menú lateral de capacitaciones.")

fin += len('    </aside>')

menu = """    <aside class="sidebar">
        <div class="brand">Training<span>AI</span></div>
        <div class="subtitle">Sistema de gestión de capacitación</div>

        <div class="menu-title">Principal</div>
        <a href="/" class="menu-item">Panel principal</a>

        <div class="menu-title">Gestión</div>
        <a href="/empleados/" class="menu-item">Empleados</a>
        <a href="/cursos/" class="menu-item active">Cursos</a>
    </aside>"""

html = html[:inicio] + menu + html[fin:]

# Agregar botón para regresar a cursos
marcador = """        <div class="topbar">
            <h1>Gestión de capacitaciones</h1>"""

reemplazo = """        <div class="topbar">
            <h1>Gestión de capacitaciones</h1>"""

if marcador not in html:
    raise ValueError("No se encontró el encabezado de capacitaciones.")

# Insertar el botón después del texto descriptivo
descripcion = """            <p>Consulta, supervisa y actualiza las capacitaciones de los empleados.</p>
        </div>"""

nuevo = """            <p>Consulta, supervisa y actualiza las capacitaciones de los empleados.</p>
            <div style="margin-top:16px;">
                <a href="/cursos/" class="btn">Volver a cursos</a>
            </div>
        </div>"""

if "Volver a cursos" not in html:
    if descripcion not in html:
        raise ValueError("No se encontró la descripción de capacitaciones.")
    html = html.replace(descripcion, nuevo, 1)

archivo.write_text(html, encoding="utf-8")
print("Página de capacitaciones actualizada.")

print("\\nActualización terminada correctamente.")
