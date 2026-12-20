import math
from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from ..auth.decorators import require_auth
from ..extensions import db
from ..models import Experiment, VALID_EXPERIMENT_STATUSES

experiments_bp = Blueprint("experiments", __name__, url_prefix="/experiments")


def _error(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message}), status


def _format_utc(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def _serialize_experiment(exp: Experiment) -> dict:
    return {
        "id": exp.id,
        "user_id": exp.user_id,
        "name": exp.name,
        "description": exp.description,
        "backend": exp.backend,
        "shots": exp.shots,
        "circuit_depth": exp.circuit_depth,
        "status": exp.status,
        "results_json": exp.results_json,
        "created_at": _format_utc(exp.created_at),
        "updated_at": _format_utc(exp.updated_at),
    }


def _get_authorized_experiment(experiment_id: int, write: bool = False):
    experiment = db.session.get(Experiment, experiment_id)
    if experiment is None:
        return None, _error("NOT_FOUND", "Experiment not found.", 404)

    is_owner = experiment.user_id == g.current_user_id
    is_admin = g.current_user_role == "admin"
    is_lab_lead_read = (g.current_user_role == "lab_lead") and (not write)

    if not (is_owner or is_admin or is_lab_lead_read):
        return None, _error("NOT_FOUND", "Experiment not found.", 404)

    return experiment, None


@experiments_bp.get("/ping")
@require_auth
def ping():
    return "experiments ok", 200


@experiments_bp.route("", methods=["POST"])
@require_auth
def create_experiment():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return _error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    raw_name = data.get("name")
    if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
        return _error("MISSING_FIELD", "Field 'name' is required.", 400)
    if not isinstance(raw_name, str):
        return _error("INVALID_FIELD", "Field 'name' must be a non-empty string.", 400)
    name = raw_name.strip()

    raw_backend = data.get("backend")
    if raw_backend is None or (isinstance(raw_backend, str) and not raw_backend.strip()):
        return _error("MISSING_FIELD", "Field 'backend' is required.", 400)
    if not isinstance(raw_backend, str):
        return _error("INVALID_FIELD", "Field 'backend' must be a non-empty string.", 400)
    backend = raw_backend.strip()

    shots = data.get("shots", 1024)
    if isinstance(shots, bool) or not isinstance(shots, int) or shots <= 0:
        return _error("INVALID_FIELD", "Field 'shots' must be a positive integer.", 400)

    circuit_depth = data.get("circuit_depth")
    if circuit_depth is not None:
        if isinstance(circuit_depth, bool) or not isinstance(circuit_depth, int) or circuit_depth < 0:
            return _error("INVALID_FIELD", "Field 'circuit_depth' must be an integer >= 0.", 400)

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        return _error("INVALID_FIELD", "Field 'description' must be a string.", 400)

    experiment = Experiment(
        user_id=g.current_user_id,
        name=name,
        backend=backend,
        shots=shots,
        description=description,
        circuit_depth=circuit_depth,
    )
    db.session.add(experiment)
    db.session.commit()

    return jsonify(_serialize_experiment(experiment)), 201


@experiments_bp.get("")
@require_auth
def list_experiments():
    raw_page = request.args.get("page", "1")
    raw_per_page = request.args.get("per_page", "20")

    try:
        page = int(raw_page)
        per_page = int(raw_per_page)
    except (TypeError, ValueError):
        return _error("INVALID_PARAM", "Query parameters 'page' and 'per_page' must be integers.", 400)

    if page <= 0 or per_page <= 0 or per_page > 50:
        return _error(
            "INVALID_PARAM",
            "Query parameter 'page' must be >= 1 and 'per_page' must be between 1 and 50.",
            400,
        )

    base_query = Experiment.query.filter_by(user_id=g.current_user_id)
    total = base_query.count()
    pages = math.ceil(total / per_page) if total > 0 else 0
    offset = (page - 1) * per_page

    experiments = (
        base_query.order_by(Experiment.id.asc())
        .limit(per_page)
        .offset(offset)
        .all()
    )

    return (
        jsonify(
            {
                "items": [_serialize_experiment(exp) for exp in experiments],
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": pages,
            }
        ),
        200,
    )


@experiments_bp.get("/<int:experiment_id>")
@require_auth
def get_experiment(experiment_id: int):
    experiment, err = _get_authorized_experiment(experiment_id, write=False)
    if err is not None:
        return err

    return jsonify(_serialize_experiment(experiment)), 200


PATCH_ALLOWED_FIELDS = {
    "name",
    "description",
    "backend",
    "shots",
    "circuit_depth",
    "status",
    "results_json",
}

@experiments_bp.patch("/<int:experiment_id>")
@require_auth
def update_experiment(experiment_id: int):
    experiment, err = _get_authorized_experiment(experiment_id, write=True)
    if err is not None:
        return err

    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return _error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    updates = {k: v for k, v in data.items() if k in PATCH_ALLOWED_FIELDS}
    if not updates:
        return _error("INVALID_JSON", "Request body must include at least one patchable field.", 400)

    if "name" in updates:
        raw_name = updates["name"]
        if not isinstance(raw_name, str) or not raw_name.strip():
            return _error("INVALID_FIELD", "Field 'name' must be a non-empty string.", 400)
        experiment.name = raw_name.strip()

    if "backend" in updates:
        raw_backend = updates["backend"]
        if not isinstance(raw_backend, str) or not raw_backend.strip():
            return _error("INVALID_FIELD", "Field 'backend' must be a non-empty string.", 400)
        experiment.backend = raw_backend.strip()

    if "description" in updates:
        description = updates["description"]
        if description is not None and not isinstance(description, str):
            return _error("INVALID_FIELD", "Field 'description' must be a string or null.", 400)
        experiment.description = description

    if "shots" in updates:
        shots = updates["shots"]
        if isinstance(shots, bool) or not isinstance(shots, int) or shots <= 0:
            return _error("INVALID_FIELD", "Field 'shots' must be a positive integer.", 400)
        experiment.shots = shots

    if "circuit_depth" in updates:
        circuit_depth = updates["circuit_depth"]
        if circuit_depth is not None:
            if isinstance(circuit_depth, bool) or not isinstance(circuit_depth, int) or circuit_depth < 0:
                return _error("INVALID_FIELD", "Field 'circuit_depth' must be an integer >= 0 or null.", 400)
        experiment.circuit_depth = circuit_depth

    if "status" in updates:
        status = updates["status"]
        if not isinstance(status, str) or status not in VALID_EXPERIMENT_STATUSES:
            return _error(
                "INVALID_FIELD",
                f"Field 'status' must be one of: {', '.join(VALID_EXPERIMENT_STATUSES)}.",
                400,
            )
        experiment.status = status

    if "results_json" in updates:
        results_json = updates["results_json"]
        if results_json is not None and not isinstance(results_json, str):
            return _error("INVALID_FIELD", "Field 'results_json' must be a string or null.", 400)
        experiment.results_json = results_json

    experiment.updated_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify(_serialize_experiment(experiment)), 200


@experiments_bp.delete("/<int:experiment_id>")
@require_auth
def delete_experiment(experiment_id: int):
    experiment, err = _get_authorized_experiment(experiment_id, write=True)
    if err is not None:
        return err

    db.session.delete(experiment)
    db.session.commit()
    return "", 204