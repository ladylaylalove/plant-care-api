from flask import Blueprint, jsonify

from plant_care.auth import admin_required, login_required
from plant_care.extensions import db
from plant_care.models import User
from plant_care.serializers import user_to_dict

# Admin-only routes; every path here is prefixed with /admin
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/users")
@login_required   # 1st: valid token -> g.current_user, else 401
@admin_required   # 2nd: role == "admin", else 403
def list_users():
    """List every user with their role. Admins only."""
    users = db.session.execute(db.select(User).order_by(User.id)).scalars().all()
    return jsonify([{**user_to_dict(u), "role": u.role} for u in users]), 200
