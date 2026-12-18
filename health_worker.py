import httpx
from database import SessionLocal
from models import StreamSource

def check_all_sources():
    db = SessionLocal()
    try:
        sources = db.query(StreamSource).all()
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            for src in sources:
                try:
                    resp = client.head(src.stream_url)
                    src.is_alive = resp.status_code in (200, 206, 302)
                except Exception:
                    src.is_alive = False
        db.commit()
        print(f"[HealthCheck] Checked {len(sources)} stream sources.")
    finally:
        db.close()
