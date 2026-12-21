from flask import Blueprint, jsonify

# Group for general app routes; registered inside create_app()
main_bp = Blueprint("main", __name__)


@main_bp.get("/health")
def health():
    """Liveness check: fast, no database, no secrets."""
    return jsonify({"status": "ok", "service": "plant-care-api"}), 200
