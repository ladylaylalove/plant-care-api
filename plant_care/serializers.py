from datetime import timezone


def user_to_dict(user):
    """Public user fields only; never password_hash."""
    created = user.created_at
    if created.tzinfo is None:  # SQLite returns naive datetimes; values are UTC
        created = created.replace(tzinfo=timezone.utc)
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "created_at": created.isoformat(),
    }
