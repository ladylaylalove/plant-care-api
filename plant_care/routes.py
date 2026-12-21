from flask import Blueprint

# Group for general app routes; registered inside create_app()
main_bp = Blueprint("main", __name__)
