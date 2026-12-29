from app.extensions import db

class ForecastEvaluation(db.Model):

    __tablename__ = "forecast_evaluation"

    run_id = db.Column(
        db.String(36),
        db.ForeignKey(
            "forecast_run.run_id",
            ondelete="CASCADE"
        ),
        primary_key=True
    )

    category = db.Column(
        db.String(100),
        primary_key=True
    )

    records = db.Column(
        db.Integer,
        nullable=False
    )

    baseline_wape = db.Column(db.Float)
    model_wape = db.Column(db.Float)
    improvement_pct = db.Column(db.Float)

    selected_model = db.Column(
        db.String(30),
        nullable=False
    )

    holdout_start = db.Column(
        db.Date,
        nullable=False
    )

    holdout_end = db.Column(
        db.Date,
        nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "records > 0",
            name="ck_evaluation_records"
        ),
        db.CheckConstraint(
            "baseline_wape >= 0",
            name="ck_evaluation_baseline"
        ),
        db.CheckConstraint(
            "model_wape >= 0",
            name="ck_evaluation_model"
        ),
        db.CheckConstraint(
            "selected_model IN "
            "('seasonal_naive', 'lightgbm')",
            name="ck_evaluation_selected"
        ),
        db.CheckConstraint(
            "holdout_end >= holdout_start",
            name="ck_evaluation_dates"
        ),
    )

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "category": self.category,
            "records": self.records,
            "baseline_wape": self.baseline_wape,
            "model_wape": self.model_wape,
            "improvement_pct": self.improvement_pct,
            "selected_model": self.selected_model,
            "holdout_start": self.holdout_start.isoformat(),
            "holdout_end": self.holdout_end.isoformat()
        }