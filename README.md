# Shortly

Shortly is a simple URL shortener built with FastAPI, SQLAlchemy, HTML, CSS, and JavaScript.

The UI, API, redirects, and database can all run on Render.

## System Design
<img width="875" height="497" alt="image" src="https://github.com/user-attachments/assets/d68ff2af-7508-46c9-8318-2a2a4212c445" />


## Features

- Generate a 7-character short code using SHA-256 and Base64 URL-safe encoding
- Create an optional custom code
- Set an optional expiration time in hours
- Redirect to the original HTTP or HTTPS URL
- Count link clicks
- Remove expired links when they are accessed
- Automatically migrate the SQLite or PostgreSQL database schema
- Serve the frontend and backend from one service

## Project structure

```text
app/
  config.py       Application settings
  database.py     SQLAlchemy and database connection
  main.py         FastAPI routes
  models.py       ShortLink database model
static/
  app.js          Frontend form behavior
  styles.css      Responsive UI styles
templates/
  index.html      Main page
render.yaml       Render Blueprint
requirements.txt  Python dependencies
```

## Environment variables

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | PostgreSQL or SQLite database connection |
| `BASE_URL` | Yes in production | Public Render URL used to build short URLs |

Example local configuration:

```text
DATABASE_URL=sqlite:///./shortly.db
BASE_URL=http://localhost:8000
```

Example production configuration:

```text
DATABASE_URL=<Render PostgreSQL internal connection URL>
BASE_URL=https://shortly-xxxx.onrender.com
```

Do not add `PORT`; Render supplies it automatically.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

The local database is stored in `shortly.db`.

## Deploy to Render

1. Push the repository to GitHub.
2. Open the Render dashboard.
3. Select **Blueprints**.
4. Create a new Blueprint from the repository.
5. Select `render.yaml`.
6. Approve creation of the `shortly-db` PostgreSQL database and `shortly` web service.
7. Set `BASE_URL` to the public web-service URL.
8. Wait for the first deployment to finish.

The Blueprint sets `DATABASE_URL` automatically.

Verify deployment at:

```text
https://your-service.onrender.com/health
```

Expected response:

```json
{"status":"ok"}
```

## API

### Create a link

```http
POST /api/links
Content-Type: application/json
```

Example request:

```json
{
  "destination": "https://example.com/very/long/url",
  "custom_code": "example",
  "expires_in_hours": 24
}
```

PowerShell example:

```powershell
$body = @{
  destination = "https://example.com/very/long/url"
  custom_code = "example"
  expires_in_hours = 24
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "https://your-service.onrender.com/api/links" `
  -ContentType "application/json" `
  -Body $body
```

Example response:

```json
{
  "code": "example",
  "destination": "https://example.com/very/long/url",
  "short_url": "https://your-service.onrender.com/example",
  "click_count": 0,
  "expires_at": "2026-12-22T12:00:00"
}
```

Omit `custom_code` to generate a 7-character code.

Omit `expires_in_hours` to make the link permanent.

The maximum expiration is 8760 hours, which is one year.

### Get link details

```http
GET /api/links/{code}
```

### Redirect

```http
GET /{code}
```

Opening the short URL redirects with HTTP `307` and increments `click_count`.

An expired or deleted link returns HTTP `410 Gone`.

## UI behavior

The main page supports:

- Long destination URL
- Optional custom code
- Optional expiration duration in hours
- Copy-to-clipboard result
- No expiration when the expiration field is left empty

The UI includes a **My Profile** link to:

```text
https://prod.d1tzxep7t5h00a.amplifyapp.com/
```

## Database

Render PostgreSQL stores records in the `short_links` table:

| Column | Description |
|---|---|
| `code` | Short code, primary key |
| `destination` | Original HTTP or HTTPS URL |
| `click_count` | Number of redirects |
| `created_at` | Creation timestamp |
| `expires_at` | Optional expiration timestamp |

Render does not provide a visual table editor. Use PSQL or a PostgreSQL GUI with the external connection URL.
