import os
import httpx
from sqlalchemy.orm import Session
from models import MediaItem, StreamSource, SubtitleTrack

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
TMDB_IMG = "https://image.tmdb.org/t/p"

def seed_demo_catalog(db: Session):
    if db.query(MediaItem).count() > 0:
        return

    demo_movies = [
        {
            "tmdb_id": 1001,
            "title": "Tears of Steel",
            "overview": "In an apocalyptic Amsterdam, a group of soldiers and scientists fight to save the world from destructive robots.",
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Tears_of_Steel_poster.jpg/600px-Tears_of_Steel_poster.jpg",
            "backdrop_url": "https://mango.blender.org/wp-content/uploads/2013/05/01_thom_celia_bridge.jpg",
            "release_year": "2012",
            "rating": 8.4,
            "category": "trending",
            "genre": "Sci-Fi",
            "hls": "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8"
        },
        {
            "tmdb_id": 1002,
            "title": "Big Buck Bunny",
            "overview": "A giant, gentle rabbit deals with three bullying rodents in a lush forest.",
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Big_buck_bunny_poster_big.jpg/600px-Big_buck_bunny_poster_big.jpg",
            "backdrop_url": "https://peach.blender.org/wp-content/uploads/title_anouncement.jpg",
            "release_year": "2008",
            "rating": 8.1,
            "category": "popular",
            "genre": "Animation",
            "hls": "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8"
        },
        {
            "tmdb_id": 1003,
            "title": "Sintel",
            "overview": "A lonely young woman searches for a baby dragon she befriended and named Scales.",
            "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8f/Sintel_poster.jpg/600px-Sintel_poster.jpg",
            "backdrop_url": "https://durian.blender.org/wp-content/uploads/2010/06/sintel_trailer_1080p.jpg",
            "release_year": "2010",
            "rating": 8.7,
            "category": "top_rated",
            "genre": "Fantasy",
            "hls": "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8"
        },
    ]

    for m in demo_movies:
        item = MediaItem(
            tmdb_id=m["tmdb_id"],
            title=m["title"],
            overview=m["overview"],
            poster_url=m["poster_url"],
            backdrop_url=m["backdrop_url"],
            release_year=m["release_year"],
            rating=m["rating"],
            category=m["category"],
            genre=m["genre"],
        )
        db.add(item)
        db.flush()
        db.add(StreamSource(
            media_id=item.id,
            server_name="Main CDN (HLS Auto)",
            quality="1080p",
            stream_url=m["hls"],
            is_alive=True,
        ))
        db.add(SubtitleTrack(
            media_id=item.id,
            language="English",
            lang_code="en",
            subtitle_url="https://bitdash-a.akamaihd.net/content/sintel/subtitles/subtitles_en.vtt",
        ))
    db.commit()

async def sync_tmdb_trending(db: Session):
    if not TMDB_API_KEY:
        return {"status": "skipped", "reason": "TMDB_API_KEY not set"}

    url = f"https://api.themoviedb.org/3/trending/movie/week?api_key={TMDB_API_KEY}"
    async with httpx.AsyncClient() as client:
        data = (await client.get(url)).json()

    added = 0
    for row in data.get("results", [])[:20]:
        if db.query(MediaItem).filter_by(tmdb_id=row["id"]).first():
            continue
        item = MediaItem(
            tmdb_id=row["id"],
            title=row.get("title", "Untitled"),
            overview=row.get("overview", ""),
            poster_url=f"{TMDB_IMG}/w500{row.get('poster_path')}" if row.get("poster_path") else "",
            backdrop_url=f"{TMDB_IMG}/w1280{row.get('backdrop_path')}" if row.get("backdrop_path") else "",
            release_year=(row.get("release_date") or "")[:4],
            rating=round(row.get("vote_average", 0.0), 1),
            category="trending",
            genre="Movie",
        )
        db.add(item)
        added += 1
    db.commit()
    return {"status": "synced", "added": added}
