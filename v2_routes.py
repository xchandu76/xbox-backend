from fastapi import APIRouter, HTTPException

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "xbox-backend-v2"}

@router.get("/api/v2/stream/{media_type}/{tmdb_id}")
async def get_streams_v2(media_type: str, tmdb_id: int, season: int = 1, episode: int = 1):
    if media_type == "movie":
        servers = [
            {"name": "VidLink (Multi-Quality)", "type": "embed", "qualities": ["360p", "480p", "720p", "1080p"], "url": f"https://vidlink.pro/movie/{tmdb_id}"},
            {"name": "AutoEmbed (Multi-Lang)", "type": "embed", "qualities": ["360p", "480p", "720p", "1080p"], "url": f"https://player.autoembed.cc/embed/movie/{tmdb_id}"},
            {"name": "VidSrc CC", "type": "embed", "qualities": ["480p", "720p", "1080p"], "url": f"https://vidsrc.cc/v2/embed/movie/{tmdb_id}"},
            {"name": "2Embed (Fast)", "type": "embed", "qualities": ["360p", "480p", "720p"], "url": f"https://www.2embed.cc/embed/{tmdb_id}"},
            {"name": "SuperEmbed", "type": "embed", "qualities": ["360p", "720p", "1080p"], "url": f"https://multiembed.mov/?video_id={tmdb_id}&tmdb=1"}
        ]
    elif media_type == "tv":
        servers = [
            {"name": "VidLink (Multi-Quality)", "type": "embed", "qualities": ["360p", "480p", "720p", "1080p"], "url": f"https://vidlink.pro/tv/{tmdb_id}/{season}/{episode}"},
            {"name": "AutoEmbed (Multi-Lang)", "type": "embed", "qualities": ["360p", "480p", "720p", "1080p"], "url": f"https://player.autoembed.cc/embed/tv/{tmdb_id}/{season}/{episode}"},
            {"name": "VidSrc CC", "type": "embed", "qualities": ["480p", "720p", "1080p"], "url": f"https://vidsrc.cc/v2/embed/tv/{tmdb_id}/{season}/{episode}"},
            {"name": "2Embed (Fast)", "type": "embed", "qualities": ["360p", "480p", "720p"], "url": f"https://www.2embed.cc/embedtv/{tmdb_id}&s={season}&e={episode}"},
            {"name": "SuperEmbed", "type": "embed", "qualities": ["360p", "720p", "1080p"], "url": f"https://multiembed.mov/?video_id={tmdb_id}&tmdb=1&s={season}&e={episode}"}
        ]
    else:
        raise HTTPException(status_code=400, detail="media_type must be movie or tv")

    return {
        "tmdb_id": tmdb_id,
        "media_type": media_type,
        "season": season if media_type == "tv" else None,
        "episode": episode if media_type == "tv" else None,
        "available_qualities": ["360p", "480p", "720p", "1080p"],
        "servers": servers
    }

@router.get("/api/v2/channels")
async def get_live_channels():
    return {
        "channels": [
            {"id": "ch1", "name": "Al Jazeera English", "category": "News", "type": "hls", "url": "https://live-hls-web-aje.getaj.net/AJE/index.m3u8"},
            {"id": "ch2", "name": "NASA TV Public", "category": "Science", "type": "hls", "url": "https://ntv1.akamaized.net/hls/live/2014075/NASA-NTV1-HLS/master.m3u8"},
            {"id": "ch3", "name": "Red Bull TV", "category": "Sports", "type": "hls", "url": "https://rbmn-live.akamaized.net/hls/live/590964/BoRB-AT/master.m3u8"}
        ]
    }

@router.get("/api/v2/shorts")
async def get_shorts():
    return {
        "shorts": [
            {"id": "sh1", "title": "Action Highlights", "duration": "01:30", "quality": "720p", "type": "mp4", "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4"},
            {"id": "sh2", "title": "Sci-Fi Mini Story", "duration": "02:15", "quality": "720p", "type": "mp4", "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerEscapes.mp4"}
        ]
    }
