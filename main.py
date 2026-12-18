import time
import jwt
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from apscheduler.schedulers.background import BackgroundScheduler

from database import Base, engine, get_db, SessionLocal
from models import MediaItem, StreamSource
from tmdb_service import seed_demo_catalog, sync_tmdb_trending
from health_worker import check_all_sources

JWT_SECRET = "change-this-in-production-secret"
scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_demo_catalog(db)
    db.close()
    scheduler.add_job(check_all_sources, "interval", hours=2)
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(title="MovieBox-Style Streaming API", lifespan=lifespan)

@app.get("/api/v1/home")
def get_home(db: Session = Depends(get_db)):
    all_items = db.query(MediaItem).all()
    def serialize(items):
        return [
            {
                "tmdb_id": i.tmdb_id,
                "title": i.title,
                "poster_url": i.poster_url,
                "backdrop_url": i.backdrop_url,
                "release_year": i.release_year,
                "rating": i.rating,
                "genre": i.genre,
            }
            for i in items
        ]
    return {
        "hero": serialize(all_items[:3]),
        "rows": [
            {"title": "Trending Now", "items": serialize([x for x in all_items if x.category == "trending"] or all_items)},
            {"title": "Popular Movies", "items": serialize([x for x in all_items if x.category == "popular"] or all_items)},
            {"title": "Top Rated", "items": serialize([x for x in all_items if x.category == "top_rated"] or all_items)},
        ],
    }

@app.get("/api/v1/search")
def search_media(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    items = db.query(MediaItem).filter(MediaItem.title.ilike(f"%{q}%")).limit(30).all()
    return [{"tmdb_id": i.tmdb_id, "title": i.title, "poster_url": i.poster_url, "release_year": i.release_year, "rating": i.rating} for i in items]

@app.get("/api/v1/detail/{tmdb_id}")
def get_detail(tmdb_id: int, db: Session = Depends(get_db)):
    item = db.query(MediaItem).filter_by(tmdb_id=tmdb_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Movie not found")
    return {
        "tmdb_id": item.tmdb_id, "title": item.title, "overview": item.overview,
        "poster_url": item.poster_url, "backdrop_url": item.backdrop_url,
        "release_year": item.release_year, "rating": item.rating, "genre": item.genre,
    }

@app.get("/api/v1/sources/{tmdb_id}")
def get_sources(tmdb_id: int, db: Session = Depends(get_db)):
    item = db.query(MediaItem).filter_by(tmdb_id=tmdb_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Movie not found")
    return [{"id": s.id, "server_name": s.server_name, "quality": s.quality, "stream_url": s.stream_url} for s in item.sources if s.is_alive]

@app.get("/api/v1/subtitles/{tmdb_id}")
def get_subtitles(tmdb_id: int, db: Session = Depends(get_db)):
    item = db.query(MediaItem).filter_by(tmdb_id=tmdb_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Movie not found")
    return [{"language": sub.language, "lang_code": sub.lang_code, "subtitle_url": sub.subtitle_url} for sub in item.subtitles]

@app.post("/api/v1/playback-token/{tmdb_id}")
def create_playback_token(tmdb_id: int):
    token = jwt.encode({"tmdb_id": tmdb_id, "exp": int(time.time()) + 3600}, JWT_SECRET, algorithm="HS256")
    return {"token": token, "expires_in": 3600}

class AddSourceReq(BaseModel):
    server_name: str
    quality: str
    stream_url: str

@app.post("/api/v1/admin/sources/{tmdb_id}")
def add_source(tmdb_id: int, req: AddSourceReq, db: Session = Depends(get_db)):
    item = db.query(MediaItem).filter_by(tmdb_id=tmdb_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Movie not found")
    src = StreamSource(media_id=item.id, server_name=req.server_name, quality=req.quality, stream_url=req.stream_url, is_alive=True)
    db.add(src)
    db.commit()
    return {"status": "added", "source_id": src.id}

@app.post("/api/v1/admin/sync-tmdb")
async def trigger_tmdb_sync(db: Session = Depends(get_db)):
    return await sync_tmdb_trending(db)
