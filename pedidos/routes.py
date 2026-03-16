from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Clientes, Pizzas, Pedidos, DetallePedido
import datetime
import os

pedidos = Blueprint('pedidos', __name__, template_folder='templates')

PRECIOS_TAMANO = {
    'Chica': 40,
    'Mediana': 80,
    'Grande': 120
}
PRECIOS_INGREDIENTE = {
    'Jamon': 10,
    'Pina': 10,
    'Champinones': 10
}

CARRITO_FILE = 'carrito.txt'


def leer_carrito():
    items = []
    if not os.path.exists(CARRITO_FILE):
        return items
    with open(CARRITO_FILE, 'r', encoding='utf-8') as f:
        for linea in f:
            linea = linea.strip()
            if linea:
                partes = linea.split('|')
                items.append({
                    'tamano':       partes[0],
                    'ingredientes': partes[1],
                    'num_pizzas':   int(partes[2]),
                    'subtotal':     int(partes[3])
                })
    return items


def guardar_carrito(items):
    with open(CARRITO_FILE, 'w', encoding='utf-8') as f:
        for item in items:
            f.write(f"{item['tamano']}|{item['ingredientes']}|{item['num_pizzas']}|{item['subtotal']}\n")


def limpiar_carrito():
    if os.path.exists(CARRITO_FILE):
        os.remove(CARRITO_FILE)


@pedidos.route("/pedido", methods=['GET', 'POST'])
def pedido():

    if request.method == 'POST':
        accion = request.form.get('accion')

        nombre    = request.form.get('nombre', '')
        direccion = request.form.get('direccion', '')
        telefono  = request.form.get('telefono', '')
        fecha     = request.form.get('fecha', '')

        if accion == 'agregar':
            tamano           = request.form.get('tamano')
            ingredientes_sel = request.form.getlist('ingredientes')
            num_pizzas       = int(request.form.get('num_pizzas', 1))

            precio_base      = PRECIOS_TAMANO.get(tamano, 0)
            precio_ing       = sum(PRECIOS_INGREDIENTE.get(i, 0) for i in ingredientes_sel)
            subtotal         = (precio_base + precio_ing) * num_pizzas
            ingredientes_str = ', '.join(ingredientes_sel) if ingredientes_sel else 'Sin ingredientes'

            carrito = leer_carrito()
            carrito.append({
                'tamano':       tamano,
                'ingredientes': ingredientes_str,
                'num_pizzas':   num_pizzas,
                'subtotal':     subtotal
            })
            guardar_carrito(carrito)
            flash(f'Pizza {tamano} agregada al pedido.')

        elif accion == 'quitar':
            idx     = int(request.form.get('idx', -1))
            carrito = leer_carrito()
            if 0 <= idx < len(carrito):
                carrito.pop(idx)
                guardar_carrito(carrito)
            flash('Pizza eliminada del pedido.')

        elif accion == 'terminar':
            carrito = leer_carrito()
            if not carrito:
                flash('Agrega al menos una pizza antes de terminar.')
                return redirect(url_for('pedidos.pedido',
                    nombre=nombre, direccion=direccion,
                    telefono=telefono, fecha=fecha))

            try:
                fecha_obj = datetime.datetime.strptime(fecha, '%d-%m-%Y').date()
            except Exception:
                fecha_obj = datetime.date.today()

            cliente_db = Clientes.query.filter_by(nombre=nombre, telefono=telefono).first()
            if not cliente_db:
                cliente_db = Clientes(nombre=nombre, direccion=direccion, telefono=telefono)
                db.session.add(cliente_db)
                db.session.flush()

            total        = sum(item['subtotal'] for item in carrito)
            pedido_nuevo = Pedidos(id_cliente=cliente_db.id_cliente, fecha=fecha_obj, total=total)
            db.session.add(pedido_nuevo)
            db.session.flush()

            for item in carrito:
                ing_str = item['ingredientes']
                pizza   = Pizzas.query.filter_by(tamano=item['tamano'], ingredientes=ing_str).first()
                if not pizza:
                    precio_u = item['subtotal'] // item['num_pizzas']
                    pizza    = Pizzas(tamano=item['tamano'], ingredientes=ing_str, precio=precio_u)
                    db.session.add(pizza)
                    db.session.flush()

                detalle = DetallePedido(
                    id_pedido=pedido_nuevo.id_pedido,
                    id_pizza=pizza.id_pizza,
                    cantidad=item['num_pizzas'],
                    subtotal=item['subtotal']
                )
                db.session.add(detalle)

            db.session.commit()
            limpiar_carrito()
            flash(f'Pedido registrado correctamente. Total a pagar: ${total}')
            return redirect(url_for('pedidos.pedido'))

        # Después de agregar o quitar, redirigir conservando datos del cliente
        return redirect(url_for('pedidos.pedido',
            nombre=nombre, direccion=direccion,
            telefono=telefono, fecha=fecha))

    # GET — leer datos del cliente desde query string (vienen del redirect)
    cliente_temp = {
        'nombre':    request.args.get('nombre', ''),
        'direccion': request.args.get('direccion', ''),
        'telefono':  request.args.get('telefono', ''),
        'fecha':     request.args.get('fecha', '')
    }

    carrito      = leer_carrito()
    total_actual = sum(item['subtotal'] for item in carrito)

    hoy        = datetime.date.today()
    ventas_hoy = (
        db.session.query(Clientes.nombre, db.func.sum(Pedidos.total).label('total'))
        .join(Pedidos, Pedidos.id_cliente == Clientes.id_cliente)
        .filter(Pedidos.fecha == hoy)
        .group_by(Clientes.nombre)
        .all()
    )
    total_dia = sum(v.total for v in ventas_hoy)

    return render_template(
        "pedidos/pedido.html",
        carrito=carrito,
        total_actual=total_actual,
        ventas_hoy=ventas_hoy,
        total_dia=total_dia,
        cliente_temp=cliente_temp
    )