from app.extensions import db


class ForecastRun(db.Model):
    __tablename__ = "forecast_run"

    run_id = db.Column(db.CHAR(36), primary_key=True)
    status = db.Column(db.String(20), nullable=False)
    horizon_weeks = db.Column(db.Integer, nullable=False)

    created_at = db.Column(
        db.TIMESTAMP,
        server_default=db.func.current_timestamp()
    )