from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ecoriego2026"

sistema = {
    "humedad": 30,
    "humedad_minima": 40,
    "agua": 80,
    "distancia": 20,
    "bomba": False,
    "fallo_bomba": False,
    "modo": "Automatico",
    "electricidad": True,
    "respaldo": True,
    "tipo_bomba": "Electrica",
    "diagnostico": "Sin fallos detectados"
}

# BASE DE DATOS
def conectar():
    conexion = sqlite3.connect("riego.db")
    conexion.row_factory = sqlite3.Row
    return conexion

def crear_tabla():
    conexion = conectar()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS historial (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            humedad INTEGER NOT NULL,
            evento TEXT NOT NULL
        )
    """)
    conexion.commit()
    conexion.close()

def registrar(evento):
    conexion = conectar()
    conexion.execute(
        "INSERT INTO historial (fecha, humedad, evento) VALUES (?, ?, ?)",
        (
            datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            sistema["humedad"],
            evento
        )
    )
    conexion.commit()
    conexion.close()

# ACTUALIZAR DISTANCIA
def actualizar_distancia():
    sistema["distancia"] = 100 - sistema["agua"]

# SELECCIONAR FUENTE DE ENERGIA
def seleccionar_energia():
    if sistema["electricidad"]:
        sistema["tipo_bomba"] = "Electrica"
        return True

    if sistema["respaldo"]:
        sistema["tipo_bomba"] = "Gasolina"
        return True

    sistema["tipo_bomba"] = "Sin energia"
    return False

# CONTROL AUTOMATICO
def controlar_bomba():
    if sistema["modo"] != "Automatico":
        return

    if sistema["humedad"] < sistema["humedad_minima"]:
        if sistema["fallo_bomba"]:
            sistema["bomba"] = False
            return

        if sistema["agua"] <= 0:
            sistema["bomba"] = False
            return

        if seleccionar_energia():
            sistema["bomba"] = True
        else:
            sistema["bomba"] = False
    else:
        sistema["bomba"] = False

# INICIO
@app.route("/")
def inicio():
    actualizar_distancia()
    controlar_bomba()
    return render_template("index.html", sistema=sistema)

# HUMEDAD
@app.route("/humedad", methods=["GET", "POST"])
def humedad():
    if request.method == "POST":
        try:
            valor = int(request.form["humedad"])
            if 0 <= valor <= 100:
                sistema["humedad"] = valor
                registrar("Humedad del suelo modificada")
                controlar_bomba()
            else:
                flash("La humedad debe estar entre 0 y 100.")
        except (ValueError, KeyError):
            flash("Introduce un porcentaje valido.")
        return redirect(url_for("humedad"))

    controlar_bomba()
    return render_template("humedad.html", sistema=sistema)

@app.route("/cambiar_humedad", methods=["POST"])
def cambiar_humedad():
    try:
        cambio = int(request.form["cambio"])
        if cambio in [-1, 1]:
            sistema["humedad"] = max(0, min(100, sistema["humedad"] + cambio))
            registrar("Humedad modificada")
            controlar_bomba()
    except (ValueError, KeyError):
        flash("No se pudo modificar la humedad.")
    return redirect(url_for("humedad"))

# AGUA Y DISTANCIA
@app.route("/agua", methods=["GET", "POST"])
def agua():
    if request.method == "POST":
        try:
            valor = int(request.form["agua"])
            if 0 <= valor <= 100:
                sistema["agua"] = valor
                actualizar_distancia()
                registrar("Nivel de agua modificado")
                controlar_bomba()
            else:
                flash("El agua debe estar entre 0 y 100.")
        except (ValueError, KeyError):
            flash("Introduce un porcentaje valido.")
        return redirect(url_for("agua"))

    actualizar_distancia()
    return render_template("agua.html", sistema=sistema)

# SIMULACION DE RIEGO
@app.route("/simular_riego", methods=["POST"])
def simular_riego():
    controlar_bomba()

    if sistema["bomba"] and not sistema["fallo_bomba"]:
        sistema["humedad"] = min(100, sistema["humedad"] + 5)
        sistema["agua"] = max(0, sistema["agua"] - 5)
        actualizar_distancia()
        registrar("Riego simulado")
        controlar_bomba()
        flash("Riego simulado correctamente.")
    else:
        flash("No se puede regar. Revisa la bomba, el agua y la energia.")
    return redirect(url_for("humedad"))

# BOMBA
@app.route("/bomba", methods=["GET", "POST"])
def bomba():
    if request.method == "POST":
        accion = request.form.get("accion")

        if accion == "encender":
            sistema["modo"] = "Manual"
            if sistema["fallo_bomba"]:
                flash("No se puede encender: existe un fallo simulado.")
            elif sistema["agua"] <= 0:
                flash("No hay agua disponible.")
            elif seleccionar_energia():
                sistema["bomba"] = True
                registrar("Bomba encendida manualmente")
            else:
                sistema["bomba"] = False
                flash("No hay energia disponible.")

        elif accion == "apagar":
            sistema["modo"] = "Manual"
            sistema["bomba"] = False
            registrar("Bomba apagada manualmente")

        elif accion == "automatico":
            sistema["modo"] = "Automatico"
            controlar_bomba()
            registrar("Modo automatico activado")

        elif accion == "fallo":
            sistema["fallo_bomba"] = True
            sistema["bomba"] = False
            sistema["diagnostico"] = "Fallo simulado en la bomba"
            registrar("Fallo de bomba simulado")
            flash("Se detecto un fallo simulado.")

        elif accion == "reparar":
            sistema["fallo_bomba"] = False
            sistema["diagnostico"] = "Sin fallos detectados"
            registrar("Comprobacion simulada de la bomba")
            controlar_bomba()
            flash("Comprobacion simulada completada.")

        return redirect(url_for("bomba"))

    controlar_bomba()
    return render_template("bomba.html", sistema=sistema)

# ENERGIA
@app.route("/energia", methods=["GET", "POST"])
def energia():
    if request.method == "POST":
        accion = request.form.get("accion")

        if accion == "corte":
            sistema["electricidad"] = False
            registrar("Corte electrico simulado")

        elif accion == "luz":
            sistema["electricidad"] = True
            registrar("Electricidad restablecida")

        elif accion == "respaldo_on":
            sistema["respaldo"] = True
            registrar("Respaldo disponible")

        elif accion == "respaldo_off":
            sistema["respaldo"] = False
            registrar("Respaldo desactivado")

        # CORREGIDO: actualiza el tipo de bomba al instante
        seleccionar_energia()
        controlar_bomba()
        return redirect(url_for("energia"))

    controlar_bomba()
    return render_template("energia.html", sistema=sistema)

# CONFIGURACION
@app.route("/configuracion", methods=["GET", "POST"])
def configuracion():
    if request.method == "POST":
        try:
            minimo = int(request.form["humedad_minima"])
            if 0 <= minimo <= 100:
                sistema["humedad_minima"] = minimo
                registrar("Humedad minima actualizada")
                controlar_bomba()
                flash("Configuracion guardada.")
            else:
                flash("El valor debe estar entre 0 y 100.")
        except (ValueError, KeyError):
            flash("Introduce un valor valido.")
        return redirect(url_for("configuracion"))

    return render_template("configuracion.html", sistema=sistema)

# HISTORIAL
@app.route("/historial")
def historial():
    conexion = conectar()
    registros = conexion.execute(
        "SELECT * FROM historial ORDER BY id DESC"
    ).fetchall()
    conexion.close()
    return render_template("historial.html", registros=registros)

@app.route("/limpiar_historial", methods=["POST"])
def limpiar_historial():
    conexion = conectar()
    conexion.execute("DELETE FROM historial")
    conexion.commit()
    conexion.close()
    # CORREGIDO: ya no registra nada después de borrar, si no nunca queda vacío
    flash("Historial limpiado.")
    return redirect(url_for("historial"))

crear_tabla()
actualizar_distancia()

if __name__ == "__main__":
    app.run(debug=True)