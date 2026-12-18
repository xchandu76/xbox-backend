from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base

class MediaItem(Base):
    __tablename__ = "media_items"

    id = Column(Integer, primary_key=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True)
    title = Column(String, index=True)
    overview = Column(Text)
    poster_url = Column(String)
    backdrop_url = Column(String)
    release_year = Column(String)
    rating = Column(Float, default=0.0)
    category = Column(String, index=True)
    genre = Column(String, default="Action")

    sources = relationship("StreamSource", back_populates="media", cascade="all, delete")
    subtitles = relationship("SubtitleTrack", back_populates="media", cascade="all, delete")

class StreamSource(Base):
    __tablename__ = "stream_sources"

    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(Integer, ForeignKey("media_items.id"))
    server_name = Column(String)
    quality = Column(String)
    stream_url = Column(String)
    is_alive = Column(Boolean, default=True)

    media = relationship("MediaItem", back_populates="sources")

class SubtitleTrack(Base):
    __tablename__ = "subtitle_tracks"

    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(Integer, ForeignKey("media_items.id"))
    language = Column(String)
    lang_code = Column(String)
    subtitle_url = Column(String)

    media = relationship("MediaItem", back_populates="subtitles")
