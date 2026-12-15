from flask import Flask
from dotenv import load_dotenv
from app.extensions import db


def create_app():
    load_dotenv()

    from app.config import Config

    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    from app.routes import sales_bp
    app.register_blueprint(sales_bp)

    return app