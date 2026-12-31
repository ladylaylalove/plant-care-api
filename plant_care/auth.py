import re
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy.exc import IntegrityError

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


def invalid_credentials():
    """One identical 401 for every login failure, so nothing leaks about which part failed."""
    return jsonify(
        {"code": "INVALID_CREDENTIALS", "message": "invalid username or password"}
    ), 401


def auth_required_error():
    """One identical 401 for every token failure on protected routes."""
    return jsonify(
        {"code": "AUTH_REQUIRED", "message": "a valid access token is required"}
    ), 401


def expired_token_error():
    """Same 401 and error shape as other token failures, with a clearer message."""
    return jsonify(
        {"code": "AUTH_REQUIRED", "message": "access token has expired"}
    ), 401


def issue_token(user):
    """Create a signed JWT for this user, using secret and lifetime from config."""
    now = datetime.now(timezone.utc)
    lifetime = current_app.config["JWT_LIFETIME_SECONDS"]
    payload = {
        "sub": str(user.id),  # JWT spec: sub must be a string
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(seconds=lifetime),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )


def login_required(view):
    """Allow the view only with a valid Bearer token; puts the User on g.current_user."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        # 1. Read "Authorization: Bearer <token>"
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return auth_required_error()
        token = auth_header[len("Bearer "):].strip()
        if not token:
            return auth_required_error()

        # 2. Verify signature and expiry; require the claims we rely on
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=[current_app.config["JWT_ALGORITHM"]],
                options={"require": ["exp", "sub"]},
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            # Must come first: ExpiredSignatureError is a subclass of InvalidTokenError
            return expired_token_error()
        except (jwt.InvalidTokenError, ValueError):
            return auth_required_error()

        # 3. Load the user; a deleted account means the session is no longer valid
        user = db.session.get(User, user_id)
        if user is None:
            return auth_required_error()

        g.current_user = user
        return view(*args, **kwargs)

    return wrapped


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
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Another request created the same username between the check and the commit
        db.session.rollback()
        return username_taken()

    # 6. Created: public fields only
    return jsonify(user_to_dict(user)), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return invalid_credentials()

    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return invalid_credentials()

    user = db.session.execute(
        db.select(User).filter_by(username=username)
    ).scalar_one_or_none()
    if user is None or not user.check_password(password):
        return invalid_credentials()

    lifetime = current_app.config["JWT_LIFETIME_SECONDS"]
    return jsonify(
        {
            "access_token": issue_token(user),
            "token_type": "Bearer",
            "expires_in": lifetime,
            "user": user_to_dict(user),
        }
    ), 200


@auth_bp.get("/me")
@login_required
def me():
    """Return the logged-in user's public fields."""
    return jsonify(user_to_dict(g.current_user)), 200

PROFILE_EDITABLE_FIELDS = {"display_name"}
MAX_DISPLAY_NAME_LENGTH = 80


@auth_bp.patch("/me")
@login_required
def update_me():
    """Update the logged-in user's own profile; all-or-nothing, allow-listed fields only."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return validation_error("request body must be a non-empty JSON object")

    # Reject any field that isn't editable here (role, username, password_hash, typos...)
    disallowed = set(data) - PROFILE_EDITABLE_FIELDS
    if disallowed:
        return validation_error(
            f"these fields cannot be changed: {', '.join(sorted(disallowed))}"
        )

    # display_name: null clears it; otherwise a trimmed string of 1-80 characters
    display_name = data["display_name"]
    if display_name is not None:
        if not isinstance(display_name, str):
            return validation_error("display_name must be a string or null")
        display_name = display_name.strip()
        if not 1 <= len(display_name) <= MAX_DISPLAY_NAME_LENGTH:
            return validation_error(
                f"display_name must be 1-{MAX_DISPLAY_NAME_LENGTH} characters"
            )

    g.current_user.display_name = display_name
    db.session.commit()
    return jsonify(user_to_dict(g.current_user)), 200


def forbidden_error():
    """403: authenticated, but not allowed to do this."""
    return jsonify({"code": "FORBIDDEN", "message": "admin access required"}), 403


def admin_required(view):
    """Allow the view only for admins. Must run AFTER login_required."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        # g.current_user was loaded from the database by login_required,
        # so this checks the CURRENT role, not the role frozen in the token
        if g.current_user.role != "admin":
            return forbidden_error()
        return view(*args, **kwargs)

    return wrapped
