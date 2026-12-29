from flask import request, abort

def get_json_body():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        abort(
            400,
            description="A valid JSON object is required"
        )

    return data


def require_fields(data, fields):
    missing_fields = []

    for field in fields:
        value = data.get(field)

        if value is None:
            missing_fields.append(field)

        elif isinstance(value, str) and not value.strip():
            missing_fields.append(field)

    if missing_fields:
        abort(
            400,
            description=(
                "Missing required fields: "
                + ", ".join(missing_fields)
            )
        )

    return data

def optional_store_id():
    """Omit store_id (or use all) for the network view."""
    from app.extensions import db
    from app.db_models import Store

    store_id = request.args.get("store_id", "").strip()
    if not store_id or store_id.lower() == "all":
        return None
    if db.session.get(Store, store_id) is None:
        abort(404, description="Unknown store")
    return store_id
