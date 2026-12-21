# Plant Care API

A Flask REST API that helps plant owners track when each houseplant was last watered and which ones are due next.

## Requirements

- Python 3.10 or newer
- Git

## Setup

```bash
git clone https://github.com/ladylaylalove/plant-care-api.git
cd plant-care-api

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Environment variables

Copy the example file, then fill in real values:

```bash
cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Production only | Database connection string. In development it defaults to `sqlite:///dev.db` (created at `instance/dev.db`). |
| `JWT_SECRET` | Yes (once auth is added) | Secret used to sign login tokens. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`. |

`.env` is git-ignored. Never commit it.

## Database and migrations

The app uses Flask-SQLAlchemy and Flask-Migrate. Tell the `flask` command how to build the app:

```bash
export FLASK_APP="plant_care:create_app"
```

Once models exist, create and apply migrations:

```bash
flask db init                      # first time only; creates migrations/
flask db migrate -m "describe the change"
flask db upgrade
```

In development the SQLite database is created at `instance/dev.db`, which is git-ignored.

## Run the app

```bash
flask routes                       # list every URL the app serves
flask run --port 5050
```

On macOS, port 5000 is used by AirPlay Receiver, so use another port such as 5050.

## Project structure

```
plant-care-api/
├── config.py              # Development, testing and production config classes
├── plant_care/
│   ├── __init__.py        # create_app() application factory
│   ├── extensions.py      # db and migrate objects
│   └── routes.py          # main blueprint
├── requirements.txt       # Pinned dependencies
├── .env.example           # Environment variable template
└── .gitignore
```