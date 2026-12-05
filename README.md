# Simple Backend Example

A minimal FastAPI backend. It stores items in **PostgreSQL** when `DATABASE_URL` is set, and in memory otherwise (in-memory data resets when the server restarts).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

Then open:

- **Swagger UI:** http://127.0.0.1:8000/docs (try every endpoint from the browser)
- **ReDoc:** http://127.0.0.1:8000/redoc
- **OpenAPI schema:** http://127.0.0.1:8000/openapi.json

## Endpoints

| Method | Path          | Description        |
|--------|---------------|--------------------|
| GET    | `/`           | Welcome message    |
| GET    | `/health`     | Health check       |
| GET    | `/items`      | List items         |
| GET    | `/items/{id}` | Get one item       |
| POST   | `/items`      | Create an item     |
| PATCH  | `/items/{id}` | Partially update   |
| DELETE | `/items/{id}` | Delete an item     |

Example:

```bash
curl -X POST http://127.0.0.1:8000/items \
  -H "Content-Type: application/json" \
  -d '{"name": "Book", "price": 12.5}'
```

## Database

The app reads one environment variable:

| Variable       | Example                                                    | If missing             |
|----------------|------------------------------------------------------------|------------------------|
| `DATABASE_URL` | `postgresql://myapp_user:secret@localhost:5432/myapp_db`   | In-memory storage      |

The `items` table is created automatically on startup, so there are no migrations to run.
Copy `.env.example` to `.env` and put your real values there. `.env` is in `.gitignore`: never commit it.

uvicorn does not read `.env` by itself. To run locally with a database:

```bash
set -a; . ./.env; set +a
uvicorn app.main:app --reload
```

## Deployment

Run in production behind nginx, bound to localhost only:

```bash
/srv/myapp/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 3000
```

Example systemd service (`/etc/systemd/system/myapp.service`):

```ini
[Unit]
Description=My App
After=network.target postgresql.service
Wants=postgresql.service

[Service]
User=YOUR_USER
WorkingDirectory=/srv/myapp
EnvironmentFile=/srv/myapp/.env
ExecStart=/srv/myapp/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 3000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Check that the database connection works after deploying:

```bash
curl -X POST http://localhost:3000/items -H "Content-Type: application/json" -d '{"name": "Book", "price": 12.5}'
psql -h localhost -U myapp_user -d myapp_db -c 'SELECT * FROM items;'
```

## Test

Tests need no database: they use in-memory storage and in-memory SQLite.


```bash
pytest
```
