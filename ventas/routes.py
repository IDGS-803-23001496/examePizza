from flask import Blueprint, render_template, request, flash
from models import db, Clientes, Pedidos, DetallePedido
import forms

ventas = Blueprint('ventas', __name__, template_folder='templates')

# MySQL DAYOFWEEK: 1=domingo, 2=lunes, 3=martes, 4=miercoles,
#                  5=jueves, 6=viernes, 7=sabado
DIAS_MAP = {
    'domingo': 1,
    'lunes': 2,
    'martes': 3,
    'miércoles': 4, 'miercoles': 4,
    'jueves': 5,
    'viernes': 6,
    'sábado': 7, 'sabado': 7
}

MESES_MAP = {
    'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
    'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
    'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
}

@ventas.route("/ventas", methods=['GET', 'POST'])
def index():
    dia_form = forms.ConsultaDiaForm(request.form)
    mes_form = forms.ConsultaMesForm(request.form)
    resultados_dia = []
    resultados_mes = []
    total_mes = 0
    tipo_consulta = None

    # Historial completo — siempre visible independiente del filtro
    historial = (
        db.session.query(
            Clientes.nombre,
            Pedidos.fecha,
            db.cast(Pedidos.total, db.Integer).label('total'),
            Pedidos.id_pedido
        )
        .join(Pedidos, Pedidos.id_cliente == Clientes.id_cliente)
        .order_by(Pedidos.fecha.desc())
        .all()
    )

    if request.method == 'POST':
        tipo_consulta = request.form.get('tipo_consulta')

        if tipo_consulta == 'dia':
            dia_nombre = request.form.get('dia', '').strip().lower()
            num_dia = DIAS_MAP.get(dia_nombre)
            if num_dia is not None:
                resultados_dia = (
                    db.session.query(
                        Clientes.nombre,
                        Pedidos.fecha,
                        db.cast(Pedidos.total, db.Integer).label('total'),
                        Pedidos.id_pedido
                    )
                    .join(Pedidos, Pedidos.id_cliente == Clientes.id_cliente)
                    .filter(db.func.dayofweek(Pedidos.fecha) == num_dia)
                    .all()
                )
            else:
                flash('Día no reconocido. Usa: lunes, martes, miércoles...')

        elif tipo_consulta == 'mes':
            mes_nombre = request.form.get('mes', '').strip().lower()
            num_mes = MESES_MAP.get(mes_nombre)
            if num_mes is not None:
                resultados_mes = (
                    db.session.query(
                        Clientes.nombre,
                        Pedidos.fecha,
                        db.cast(Pedidos.total, db.Integer).label('total'),
                        Pedidos.id_pedido
                    )
                    .join(Pedidos, Pedidos.id_cliente == Clientes.id_cliente)
                    .filter(db.func.month(Pedidos.fecha) == num_mes)
                    .all()
                )
                total_mes = sum(r.total for r in resultados_mes)
            else:
                flash('Mes no reconocido. Usa: enero, febrero, marzo...')

    return render_template(
        "ventas/ventas.html",
        dia_form=dia_form,
        mes_form=mes_form,
        resultados_dia=resultados_dia,
        resultados_mes=resultados_mes,
        total_mes=total_mes,
        tipo_consulta=tipo_consulta,
        historial=historial
    )


@ventas.route("/ventas/detalle/<int:id_pedido>")
def detalle(id_pedido):
    pedido_obj = Pedidos.query.get_or_404(id_pedido)
    detalles = DetallePedido.query.filter_by(id_pedido=id_pedido).all()
    return render_template("ventas/detalle.html", pedido=pedido_obj, detalles=detalles)