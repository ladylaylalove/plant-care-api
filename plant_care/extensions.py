from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# Created without an app; attached inside create_app with init_app()
db = SQLAlchemy()
migrate = Migrate()
