import asyncio
import os
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Xbox Streaming API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_POSTER = "https://image.tmdb.org/t/p/w500"
IMG_BACKDROP = "https://image.tmdb.org/t/p/w1280"

def format_item(item: dict, default_type: str = "movie"):
    media_type = item.get("media_type", default_type)
    if media_type not in ("movie", "tv"):
        return None
    title = item.get("title") or item.get("name") or "Untitled"
    date = item.get("release_date") or item.get("first_air_date") or ""
    return {
        "tmdb_id": item.get("id"),
        "media_type": media_type,
        "title": title,
        "poster_url": f"{IMG_POSTER}{item['poster_path']}" if item.get("poster_path") else "",
        "backdrop_url": f"{IMG_BACKDROP}{item['backdrop_path']}" if item.get("backdrop_path") else "",
        "release_year": date[:4] if date else "",
        "rating": round(float(item.get("vote_average", 0)), 1),
        "adult": bool(item.get("adult", False)),
        "overview": item.get("overview", "")
    }

async def tmdb_get(path: str, params: dict = None):
    if not TMDB_API_KEY:
        raise HTTPException(status_code=500, detail="TMDB_API_KEY missing in Render Environment")
    q = {"api_key": TMDB_API_KEY, "language": "en-US"}
    if params:
        q.update(params)
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(f"{TMDB_BASE}{path}", params=q)
        if r.status_code != 200:
            raise HTTPException(status_code=r.status_code, detail="TMDB API error")
        return r.json()

@app.get("/")
def root():
    return {"status": "online", "app": "Xbox API v2.0", "features": ["movies", "tv", "search", "adult", "multi-server-hd"]}

@app.get("/api/v1/home")
async def get_home(adult: bool = Query(False)):
    inc_adult = "true" if adult else "false"
    tasks = [
        tmdb_get("/trending/movie/day"),
        tmdb_get("/trending/tv/day"),
        tmdb_get("/discover/movie", {"with_original_language": "hi", "sort_by": "popularity.desc", "include_adult": inc_adult}),
        tmdb_get("/discover/tv", {"with_original_language": "hi", "sort_by": "popularity.desc"}),
        tmdb_get("/discover/movie", {"with_original_language": "ta|te|ml|kn", "sort_by": "popularity.desc", "include_adult": inc_adult}),
        tmdb_get("/discover/tv", {"with_genres": "16", "with_original_language": "ja", "sort_by": "popularity.desc"}),
        tmdb_get("/discover/tv", {"with_original_language": "ko", "sort_by": "popularity.desc"}),
        tmdb_get("/discover/tv", {"with_genres": "80", "sort_by": "popularity.desc"}),
        tmdb_get("/discover/movie", {"with_genres": "28,878", "sort_by": "popularity.desc", "include_adult": inc_adult}),
        tmdb_get("/discover/movie", {"with_genres": "27", "sort_by": "popularity.desc", "include_adult": inc_adult}),
        tmdb_get("/discover/movie", {"with_genres": "35", "sort_by": "popularity.desc", "include_adult": inc_adult}),
        tmdb_get("/movie/popular"),
        tmdb_get("/tv/top_rated"),
    ]
    res = await asyncio.gather(*tasks, return_exceptions=True)

    def parse(idx, mtype):
        d = res[idx] if isinstance(res[idx], dict) else {}
        return [x for x in (format_item(i, mtype) for i in d.get("results", [])) if x]

    t_movies = parse(0, "movie")
    rows = [
        {"title": "Trending Movies", "items": t_movies},
        {"title": "Trending Web Series", "items": parse(1, "tv")},
        {"title": "Bollywood & Hindi Movies", "items": parse(2, "movie")},
        {"title": "Hindi Web Series", "items": parse(3, "tv")},
        {"title": "South Indian Blockbusters", "items": parse(4, "movie")},
        {"title": "Top Anime Series", "items": parse(5, "tv")},
        {"title": "K-Drama Hits", "items": parse(6, "tv")},
        {"title": "Crime & Thriller Series", "items": parse(7, "tv")},
        {"title": "Hollywood Action & Sci-Fi", "items": parse(8, "movie")},
        {"title": "Horror & Mystery Movies", "items": parse(9, "movie")},
        {"title": "Comedy & Family Hits", "items": parse(10, "movie")},
        {"title": "Popular Movies", "items": parse(11, "movie")},
        {"title": "Top Rated Web Series", "items": parse(12, "tv")},
    ]

    if adult:
        adult_res = await tmdb_get("/discover/movie", {
            "include_adult": "true",
            "sort_by": "popularity.desc",
            "certification_country": "US",
            "certification": "NC-17"
        })
        adult_items = [x for x in (format_item(i, "movie") for i in adult_res.get("results", [])) if x]
        rows.append({"title": "18+ Adult Content", "items": adult_items})

    return {"hero": t_movies[:5], "rows": rows}

@app.get("/api/v1/search")
async def search_content(q: str = Query(..., min_length=1), adult: bool = Query(False)):
    data = await tmdb_get("/search/multi", {"query": q, "include_adult": "true" if adult else "false"})
    results = [x for x in (format_item(i) for i in data.get("results", [])) if x]
    return {"query": q, "count": len(results), "results": results}

@app.get("/api/v1/details/{media_type}/{tmdb_id}")
async def get_details(media_type: str, tmdb_id: int):
    if media_type not in ("movie", "tv"):
        raise HTTPException(status_code=400, detail="media_type must be movie or tv")
    data = await tmdb_get(f"/{media_type}/{tmdb_id}", {"append_to_response": "videos"})
    info = format_item(data, media_type)
    info["genres"] = [g["name"] for g in data.get("genres", [])]
    info["trailers"] = [
        f"https://www.youtube.com/watch?v={v['key']}"
        for v in data.get("videos", {}).get("results", [])
        if v.get("site") == "YouTube" and v.get("type") in ("Trailer", "Teaser")
    ]
    if media_type == "tv":
        info["number_of_seasons"] = data.get("number_of_seasons", 1)
        info["seasons"] = [
            {
                "season_number": s["season_number"],
                "name": s["name"],
                "episode_count": s["episode_count"],
                "poster_url": f"{IMG_POSTER}{s['poster_path']}" if s.get("poster_path") else ""
            }
            for s in data.get("seasons", []) if s.get("season_number", 0) > 0
        ]
    return info

@app.get("/api/v1/tv/{tmdb_id}/season/{season_number}")
async def get_season_episodes(tmdb_id: int, season_number: int):
    data = await tmdb_get(f"/tv/{tmdb_id}/season/{season_number}")
    episodes = [
        {
            "episode_number": ep["episode_number"],
            "name": ep["name"],
            "overview": ep.get("overview", ""),
            "still_url": f"{IMG_POSTER}{ep['still_path']}" if ep.get("still_path") else "",
            "air_date": ep.get("air_date", "")
        }
        for ep in data.get("episodes", [])
    ]
    return {"tmdb_id": tmdb_id, "season_number": season_number, "episodes": episodes}

@app.get("/api/v1/stream/{media_type}/{tmdb_id}")
async def get_streams(media_type: str, tmdb_id: int, season: int = 1, episode: int = 1):
    if media_type == "movie":
        servers = [
            {"name": "Server 1 (VidSrc HD)", "quality": "1080p", "url": f"https://vidsrc.cc/v2/embed/movie/{tmdb_id}"},
            {"name": "Server 2 (AutoEmbed HD)", "quality": "1080p", "url": f"https://player.autoembed.cc/embed/movie/{tmdb_id}"},
            {"name": "Server 3 (VidSrc Me)", "quality": "1080p", "url": f"https://vidsrc.me/embed/movie?tmdb={tmdb_id}"},
            {"name": "Server 4 (2Embed)", "quality": "720p/1080p", "url": f"https://www.2embed.cc/embed/{tmdb_id}"},
            {"name": "Server 5 (SuperEmbed)", "quality": "1080p", "url": f"https://multiembed.mov/?video_id={tmdb_id}&tmdb=1"},
        ]
    elif media_type == "tv":
        servers = [
            {"name": "Server 1 (VidSrc HD)", "quality": "1080p", "url": f"https://vidsrc.cc/v2/embed/tv/{tmdb_id}/{season}/{episode}"},
            {"name": "Server 2 (AutoEmbed HD)", "quality": "1080p", "url": f"https://player.autoembed.cc/embed/tv/{tmdb_id}/{season}/{episode}"},
            {"name": "Server 3 (VidSrc Me)", "quality": "1080p", "url": f"https://vidsrc.me/embed/tv?tmdb={tmdb_id}&season={season}&episode={episode}"},
            {"name": "Server 4 (2Embed)", "quality": "720p/1080p", "url": f"https://www.2embed.cc/embedtv/{tmdb_id}&s={season}&e={episode}"},
            {"name": "Server 5 (SuperEmbed)", "quality": "1080p", "url": f"https://multiembed.mov/?video_id={tmdb_id}&tmdb=1&s={season}&e={episode}"},
        ]
    else:
        raise HTTPException(status_code=400, detail="media_type must be movie or tv")
    return {"tmdb_id": tmdb_id, "media_type": media_type, "season": season if media_type == "tv" else None, "episode": episode if media_type == "tv" else None, "servers": servers}


from v2_routes import router as v2_router
app.include_router(v2_router)
