from app.api.main import main_bp
from app.api.sales import sales_bp
from app.api.forecasts import forecasts_bp
from app.api.accuracy import accuracy_bp
from app.api.recommendations import recommendations_bp


def register_blueprints(app):
    app.register_blueprint(main_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(forecasts_bp)
    app.register_blueprint(accuracy_bp)
    app.register_blueprint(recommendations_bp)
