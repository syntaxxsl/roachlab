"""RoachLab v2 — SQLAlchemy 2.0 modelleri (13 tablo)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Channel(Base, TimestampMixin):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    language: Mapped[str] = mapped_column(String(8), default="tr")
    platform: Mapped[str] = mapped_column(String(32), default="tiktok")
    handle: Mapped[str] = mapped_column(String(120), default="@roachlab")
    status: Mapped[str] = mapped_column(String(24), default="active")  # active|paused|warming
    daily_limit: Mapped[int] = mapped_column(Integer, default=6)
    shadowban_risk_score: Mapped[float] = mapped_column(Float, default=8.0)
    brand_color: Mapped[str] = mapped_column(String(16), default="#A3E635")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    videos: Mapped[list["Video"]] = relationship(back_populates="channel")


class RadarItem(Base, TimestampMixin):
    __tablename__ = "radar_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    platform: Mapped[str] = mapped_column(String(32), default="tiktok")
    source_url: Mapped[str] = mapped_column(String(400), default="")
    creator_handle: Mapped[str] = mapped_column(String(120), default="@creator")
    caption_text: Mapped[str] = mapped_column(Text, default="")
    transcript_or_hook: Mapped[str] = mapped_column(Text, default="")
    views: Mapped[int] = mapped_column(Integer, default=0)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    velocity_score: Mapped[float] = mapped_column(Float, default=0.0)
    detected_mechanic: Mapped[str] = mapped_column(String(80), default="")
    is_trending_sound: Mapped[bool] = mapped_column(Boolean, default=False)
    converted_to_pattern: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(24), default="new")  # new|adapted|converted|ignored
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CharacterBible(Base, TimestampMixin):
    __tablename__ = "character_bible"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    archetype_role: Mapped[str] = mapped_column(String(80), default="lead")  # lead|foil|third
    visual_prompt_lock: Mapped[str] = mapped_column(Text, default="")
    reference_images_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    voice_profile_id: Mapped[str] = mapped_column(String(80), default="")
    tone_style: Mapped[str] = mapped_column(String(160), default="")
    catchphrase_style: Mapped[str] = mapped_column(String(200), default="")
    speaking_pace: Mapped[float] = mapped_column(Float, default=1.0)
    cooldown_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EnvironmentBible(Base, TimestampMixin):
    __tablename__ = "environment_bible"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    visual_prompt_lock: Mapped[str] = mapped_column(Text, default="")
    lighting_style: Mapped[str] = mapped_column(String(160), default="")
    ambient_sfx: Mapped[str] = mapped_column(String(160), default="")
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LoreEvent(Base, TimestampMixin):
    __tablename__ = "lore_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    series_id: Mapped[int | None] = mapped_column(ForeignKey("series.id", ondelete="SET NULL"), nullable=True)
    episode_ref: Mapped[str] = mapped_column(String(80), default="")
    event_summary: Mapped[str] = mapped_column(Text, default="")
    involved_characters_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    callback_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Pattern(Base, TimestampMixin):
    __tablename__ = "patterns"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="comedy_mechanic")
    description: Mapped[str] = mapped_column(Text, default="")
    weight_score: Mapped[float] = mapped_column(Float, default=5.0)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_retention_rate: Mapped[float] = mapped_column(Float, default=0.0)
    avg_engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    cooldown_hours: Mapped[int] = mapped_column(Integer, default=12)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_blacklisted: Mapped[bool] = mapped_column(Boolean, default=False)
    blacklist_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Series(Base, TimestampMixin):
    __tablename__ = "series"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    premise: Mapped[str] = mapped_column(Text, default="")
    target_episodes: Mapped[int] = mapped_column(Integer, default=12)
    current_episode: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(24), default="active")
    characters_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Script(Base, TimestampMixin):
    __tablename__ = "scripts"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), nullable=True)
    series_id: Mapped[int | None] = mapped_column(ForeignKey("series.id", ondelete="SET NULL"), nullable=True)
    pattern_id: Mapped[int | None] = mapped_column(ForeignKey("patterns.id", ondelete="SET NULL"), nullable=True)
    environment_id: Mapped[int | None] = mapped_column(
        ForeignKey("environment_bible.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    seed_input: Mapped[str] = mapped_column(Text, default="")
    lead_character_id: Mapped[int | None] = mapped_column(
        ForeignKey("character_bible.id", ondelete="SET NULL"), nullable=True
    )
    foil_character_id: Mapped[int | None] = mapped_column(
        ForeignKey("character_bible.id", ondelete="SET NULL"), nullable=True
    )
    third_character_id: Mapped[int | None] = mapped_column(
        ForeignKey("character_bible.id", ondelete="SET NULL"), nullable=True
    )
    shots_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    hook_0_2s: Mapped[str] = mapped_column(Text, default="")
    hook_ab_variants_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    hook_sharpness_score: Mapped[float] = mapped_column(Float, default=0.0)
    critic_score: Mapped[float] = mapped_column(Float, default=0.0)
    critic_feedback: Mapped[str] = mapped_column(Text, default="")
    target_duration_sec: Mapped[int] = mapped_column(Integer, default=14)
    words_per_sec_pace: Mapped[float] = mapped_column(Float, default=3.4)
    sfx_timeline_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    subtitle_style_json: Mapped[dict] = mapped_column(JSON, default=dict)
    caption_variants_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    video_prompt_9x16: Mapped[str] = mapped_column(Text, default="")
    compliance_status: Mapped[str] = mapped_column(String(24), default="clean")  # clean|censored|flagged
    compliance_notes: Mapped[str] = mapped_column(Text, default="")
    is_sponsored: Mapped[bool] = mapped_column(Boolean, default=False)
    interactive_poll_question: Mapped[str | None] = mapped_column(String(240), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="idea")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    channel: Mapped[Channel | None] = relationship()
    videos: Mapped[list["Video"]] = relationship(back_populates="script")


class Video(Base, TimestampMixin):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    script_id: Mapped[int | None] = mapped_column(ForeignKey("scripts.id", ondelete="SET NULL"), nullable=True)
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    file_or_preview_url: Mapped[str] = mapped_column(String(400), default="")
    thumbnail_url: Mapped[str] = mapped_column(String(400), default="")
    duration_sec: Mapped[float] = mapped_column(Float, default=14.0)
    is_compilation_60s: Mapped[bool] = mapped_column(Boolean, default=False)
    is_backup_pool: Mapped[bool] = mapped_column(Boolean, default=False)
    production_status: Mapped[str] = mapped_column(String(24), default="queued")
    render_progress_pct: Mapped[float] = mapped_column(Float, default=0.0)
    provider_used: Mapped[str] = mapped_column(String(80), default="simulated")
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    tiktok_publish_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    tiktok_video_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    script: Mapped[Script | None] = relationship(back_populates="videos")
    channel: Mapped[Channel | None] = relationship(back_populates="videos")


class ScheduleQueueItem(Base):
    __tablename__ = "schedule_queue"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), nullable=True)
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), nullable=True)
    platform: Mapped[str] = mapped_column(String(32), default="tiktok")
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    slot_label: Mapped[str] = mapped_column(String(80), default="")
    publish_mode: Mapped[str] = mapped_column(String(24), default="approval_required")
    priority_order: Mapped[int] = mapped_column(Integer, default=0)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="queued")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    video: Mapped[Video | None] = relationship()
    channel: Mapped[Channel | None] = relationship()


class TikTokMetric(Base):
    __tablename__ = "tiktok_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), nullable=True)
    snapshot_window: Mapped[str] = mapped_column(String(16), default="1h")
    views: Mapped[int] = mapped_column(Integer, default=0)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    saves: Mapped[int] = mapped_column(Integer, default=0)
    completion_rate: Mapped[float] = mapped_column(Float, default=0.0)
    loop_rate: Mapped[float] = mapped_column(Float, default=0.0)
    retention_drop_second: Mapped[float] = mapped_column(Float, default=7.0)
    momentum_score: Mapped[float] = mapped_column(Float, default=1.0)
    is_winner_candidate: Mapped[bool] = mapped_column(Boolean, default=False)
    estimated_revenue_usd: Mapped[float] = mapped_column(Float, default=0.0)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    video: Mapped[Video | None] = relationship()


class CommentInsight(Base, TimestampMixin):
    __tablename__ = "comment_insights"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), nullable=True)
    author_handle: Mapped[str] = mapped_column(String(120), default="@izleyici")
    comment_text: Mapped[str] = mapped_column(Text, default="")
    likes_count: Mapped[int] = mapped_column(Integer, default=0)
    tag: Mapped[str] = mapped_column(String(40), default="funny_quote")
    generated_reply_script_id: Mapped[int | None] = mapped_column(
        ForeignKey("scripts.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    video: Mapped[Video | None] = relationship()


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_secret: Mapped[bool] = mapped_column(Boolean, default=False)
    label: Mapped[str] = mapped_column(String(160), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(80), default="operator")
    action: Mapped[str] = mapped_column(String(80), default="")
    entity_type: Mapped[str] = mapped_column(String(80), default="")
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AssetVault(Base, TimestampMixin):
    """Tekrar kullanılabilir sahne / B-roll / karakter döngüsü kasası."""

    __tablename__ = "asset_vault"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    kind: Mapped[str] = mapped_column(String(40), default="background")  # background|idle_loop|broll
    file_url: Mapped[str] = mapped_column(String(400), default="")
    thumbnail_url: Mapped[str] = mapped_column(String(400), default="")
    tags_json: Mapped[list | dict] = mapped_column(JSON, default=list)
    reuse_count: Mapped[int] = mapped_column(Integer, default=0)
    saved_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CharacterRelationship(Base, TimestampMixin):
    """Karakterler arası güven/düşmanlık ve sezon arkı."""

    __tablename__ = "character_relationships"

    id: Mapped[int] = mapped_column(primary_key=True)
    character_a_id: Mapped[int] = mapped_column(ForeignKey("character_bible.id", ondelete="CASCADE"), nullable=False)
    character_b_id: Mapped[int] = mapped_column(ForeignKey("character_bible.id", ondelete="CASCADE"), nullable=False)
    trust_score: Mapped[float] = mapped_column(Float, default=5.0)
    hostility_score: Mapped[float] = mapped_column(Float, default=0.0)
    last_event: Mapped[str] = mapped_column(Text, default="")
    season_arc_suggestion: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NewsItem(Base, TimestampMixin):
    """Gündem/haber avcısı kayıtları."""

    __tablename__ = "news_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    headline: Mapped[str] = mapped_column(String(300), nullable=False)
    source: Mapped[str] = mapped_column(String(120), default="")
    url: Mapped[str] = mapped_column(String(400), default="")
    adapted_idea: Mapped[str] = mapped_column(Text, default="")
    script_id: Mapped[int | None] = mapped_column(ForeignKey("scripts.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SeasonalEvent(Base, TimestampMixin):
    """Dönemsel/takvim bazlı planlayıcı kayıtları."""

    __tablename__ = "seasonal_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    event_date: Mapped[str] = mapped_column(String(40), default="")
    concept: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="suggested")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Blooper(Base, TimestampMixin):
    """AI blooper / çekim hatası havuzu."""

    __tablename__ = "bloopers"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    file_url: Mapped[str] = mapped_column(String(400), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MerchItem(Base, TimestampMixin):
    """Viral replikten sticker/tişört taslağı."""

    __tablename__ = "merch_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    script_id: Mapped[int | None] = mapped_column(ForeignKey("scripts.id", ondelete="SET NULL"), nullable=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    kind: Mapped[str] = mapped_column(String(24), default="sticker")  # sticker|tshirt
    image_url: Mapped[str] = mapped_column(String(400), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
