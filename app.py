from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
from config import DevelopmentConfig
from models import db
from flask_migrate import Migrate

from pedidos.routes import pedidos
from ventas.routes import ventas

app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
app.config['WTF_CSRF_ENABLED'] = False

app.register_blueprint(pedidos)
app.register_blueprint(ventas)

csrf = CSRFProtect()
db.init_app(app)
migrate = Migrate(app, db)


@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


@app.route("/")
def home():
    return render_template("home.html")


if __name__ == '__main__':
    csrf.init_app(app)
    with app.app_context():
        db.create_all()
    app.run(debug=True)