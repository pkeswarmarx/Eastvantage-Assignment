# Address Book API

Minimal FastAPI address book for the Eastvantage Python assignment.

## Features

- Create, list, retrieve, update, and delete addresses.
- Store addresses in SQLite using SQLAlchemy ORM.
- Validate address text and latitude/longitude at the API boundary.
- Find addresses within a distance from given coordinates.
- Log request handling and database operations.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Optional database configuration in PowerShell:

```powershell
$env:DATABASE_URL = "sqlite:///./addresses.db"
```

## Run

```powershell
python -m uvicorn app.main:app --reload
```

Open the Swagger docs:

```text
http://127.0.0.1:8000/docs
```

## API

```http
POST /addresses
GET /addresses
GET /addresses/{address_id}
PATCH /addresses/{address_id}
DELETE /addresses/{address_id}
GET /addresses/nearby?latitude=14.5995&longitude=120.9842&distance_km=10
```

Example create request:

```json
{
  "line1": "Ayala Avenue",
  "city": "Makati",
  "country": "Philippines",
  "latitude": 14.5547,
  "longitude": 121.0244
}
```

## Tests

```powershell
python -m pytest
```
