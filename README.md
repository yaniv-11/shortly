# Shortly

A simple URL shortener built with FastAPI, SQLAlchemy, HTML, CSS, and JavaScript.

## Features

- Create random short URLs
- Create an optional custom code
- Redirect to the original URL
- Count link clicks
- Serve the UI and API from one Render web service
- Use PostgreSQL on Render

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

## Deploy everything to Render

1. Push this repository to GitHub.
2. Open the Render dashboard and select **Blueprint**.
3. Choose **New > Blueprint**.
4. Connect the repository and select `render.yaml`.
5. Approve the PostgreSQL database and web service.
6. Set `BASE_URL` to the service URL Render provides, for example:

   ```text
   https://shortly-xxxx.onrender.com
   ```

The database URL is supplied automatically from the Blueprint.

After deployment, open the Render service URL. The UI, API, redirects, and database all run on Render.

## API

Create a link:

```powershell
curl -X POST "https://your-service.onrender.com/api/links" ^
  -H "Content-Type: application/json" ^
  -d "{\"destination\":\"https://example.com/very/long/url\",\"custom_code\":\"example\"}"
```

Open `https://your-service.onrender.com/example` to redirect and increment the click count.
