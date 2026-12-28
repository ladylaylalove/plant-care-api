import re

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from plant_care.extensions import db
from plant_care.models import User
from plant_care.serializers import user_to_dict

# Auth routes; every path here is prefixed with /auth
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")
MIN_PASSWORD_LENGTH = 8


def validation_error(message):
    """Build a 400 response in the API's standard error shape."""
    return jsonify({"code": "VALIDATION_ERROR", "message": message}), 400


def username_taken():
    """Build the 409 response for a duplicate username."""
    return jsonify({"code": "USERNAME_TAKEN", "message": "username is already taken"}), 409


@auth_bp.post("/register")
def register():
    # 1. Parse JSON safely: None if the body is missing or not valid JSON
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return validation_error("request body must be a JSON object")

    username = data.get("username")
    password = data.get("password")

    # 2. Validate username
    if username is None or username == "":
        return validation_error("username is required")
    if not isinstance(username, str):
        return validation_error("username must be a string")
    if not USERNAME_PATTERN.fullmatch(username):
        return validation_error(
            "username must be 3-30 characters: letters, numbers or underscores"
        )

    # 3. Validate password
    if password is None or password == "":
        return validation_error("password is required")
    if not isinstance(password, str):
        return validation_error("password must be a string")
    if len(password) < MIN_PASSWORD_LENGTH:
        return validation_error(
            f"password must be at least {MIN_PASSWORD_LENGTH} characters"
        )

    # 4. Duplicate check -> 409
    existing = db.session.execute(
        db.select(User).filter_by(username=username)
    ).scalar_one_or_none()
    if existing is not None:
        return username_taken()

    # 5. Hash the password and save the user
    user = User(username=username, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Another request created the same username between the check and the commit
        db.session.rollback()
        return username_taken()

    # 6. Created: public fields only
    return jsonify(user_to_dict(user)), 201
