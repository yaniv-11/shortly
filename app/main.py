import base64
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, engine, get_db
from app.models import ShortLink


settings = get_settings()
app = FastAPI(title=settings.app_name)

BASE_DIR = Path(__file__).resolve().parent.parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

CUSTOM_CODE_PATTERN = "^[A-Za-z0-9_-]{3,32}$"


class CreateLinkRequest(BaseModel):
    destination: HttpUrl
    custom_code: str | None = Field(
        default=None,
        pattern=CUSTOM_CODE_PATTERN,
        description="Optional 3-32 character code",
    )
    expires_in_hours: int | None = Field(
        default=None,
        ge=1,
        le=8760,
        description="Optional link lifetime in hours",
    )


class LinkResponse(BaseModel):
    code: str
    destination: str
    short_url: str
    click_count: int
    expires_at: datetime | None


def public_url(request: Request, code: str) -> str:
    if settings.base_url:
        return f"{settings.base_url.rstrip('/')}/{code}"
    return str(request.base_url).rstrip("/") + "/" + code


def generate_code(destination: str, db: Session, length: int = 7) -> str:
    for attempt in range(20):
        hash_input = f"{destination}|{attempt}".encode("utf-8")
        digest = hashlib.sha256(hash_input).digest()
        code = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")[:length]
        code = code.replace("-", "A").replace("_", "Z")
        if db.scalar(select(ShortLink).where(ShortLink.code == code)) is None:
            return code
    raise RuntimeError("Could not generate a unique short code")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.exec_driver_sql(
                "ALTER TABLE short_links ADD COLUMN IF NOT EXISTS expires_at TIMESTAMP WITH TIME ZONE"
            )
        elif engine.dialect.name == "sqlite":
            columns = connection.exec_driver_sql("PRAGMA table_info(short_links)").fetchall()
            if "expires_at" not in {column[1] for column in columns}:
                connection.exec_driver_sql(
                    "ALTER TABLE short_links ADD COLUMN expires_at DATETIME"
                )


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/links", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
def create_link(payload: CreateLinkRequest, request: Request, db: Session = Depends(get_db)):
    if payload.destination.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Only HTTP and HTTPS URLs are allowed")

    code = payload.custom_code or generate_code(str(payload.destination), db)
    existing = db.scalar(select(ShortLink).where(ShortLink.code == code))
    if existing:
        if existing.destination == str(payload.destination) and not payload.custom_code:
            raise HTTPException(
                status_code=409,
                detail="This destination already has a short link; use a custom code to create another",
            )
        raise HTTPException(status_code=409, detail="That custom code is already in use")

    expires_at = None
    if payload.expires_in_hours is not None:
        expires_at = datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours)

    link = ShortLink(
        code=code,
        destination=str(payload.destination),
        click_count=0,
        expires_at=expires_at,
    )
    db.add(link)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That custom code is already in use")
    db.refresh(link)

    return LinkResponse(
        code=link.code,
        destination=link.destination,
        short_url=public_url(request, link.code),
        click_count=link.click_count,
        expires_at=link.expires_at,
    )


@app.get("/api/links/{code}", response_model=LinkResponse)
def get_link(code: str, request: Request, db: Session = Depends(get_db)):
    link = db.scalar(select(ShortLink).where(ShortLink.code == code))
    if link is None:
        raise HTTPException(status_code=404, detail="Short link not found")

    return LinkResponse(
        code=link.code,
        destination=link.destination,
        short_url=public_url(request, link.code),
        click_count=link.click_count,
        expires_at=link.expires_at,
    )


@app.get("/{code}")
def redirect_link(code: str, db: Session = Depends(get_db)):
    link = db.scalar(select(ShortLink).where(ShortLink.code == code))
    if link is None:
        raise HTTPException(status_code=404, detail="Short link not found")

    if link.expires_at is not None:
        expires_at = link.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            db.delete(link)
            db.commit()
            raise HTTPException(status_code=410, detail="This short link has expired")

    link.click_count += 1
    db.commit()
    return RedirectResponse(url=link.destination, status_code=307)
