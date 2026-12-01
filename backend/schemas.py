"""Pydantic v2 istek/yanıt şemaları."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- kanallar
class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    language: str = "tr"
    platform: str = "tiktok"
    handle: str = "@roachlab"
    status: str = "active"
    daily_limit: int = 6
    brand_color: str = "#A3E635"


class ChannelUpdate(BaseModel):
    name: str | None = None
    language: str | None = None
    platform: str | None = None
    handle: str | None = None
    status: str | None = None
    daily_limit: int | None = None
    shadowban_risk_score: float | None = None
    brand_color: str | None = None


# ---------------------------------------------------------------- radar
class RadarItemCreate(BaseModel):
    platform: str = "tiktok"
    source_url: str = ""
    creator_handle: str = "@creator"
    caption_text: str = ""
    transcript_or_hook: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    detected_mechanic: str = ""
    is_trending_sound: bool = False


class RadarHijackRequest(BaseModel):
    channel_id: int | None = None


# ---------------------------------------------------------------- evren
class PatternUpdate(BaseModel):
    weight_score: float | None = Field(default=None, ge=0, le=10)
    cooldown_hours: int | None = None
    is_blacklisted: bool | None = None
    blacklist_reason: str | None = None


class CharacterCreate(BaseModel):
    name: str
    archetype_role: str = "lead"
    visual_prompt_lock: str = ""
    reference_images_json: list[Any] | dict[str, Any] = Field(default_factory=list)
    voice_profile_id: str = ""
    tone_style: str = ""
    catchphrase_style: str = ""
    is_active: bool = True


class CharacterUpdate(BaseModel):
    name: str | None = None
    archetype_role: str | None = None
    visual_prompt_lock: str | None = None
    reference_images_json: list[Any] | dict[str, Any] | None = None
    voice_profile_id: str | None = None
    tone_style: str | None = None
    catchphrase_style: str | None = None
    is_active: bool | None = None


class EnvironmentCreate(BaseModel):
    name: str
    visual_prompt_lock: str = ""
    lighting_style: str = ""
    ambient_sfx: str = ""
    is_active: bool = True


class EnvironmentUpdate(BaseModel):
    name: str | None = None
    visual_prompt_lock: str | None = None
    lighting_style: str | None = None
    ambient_sfx: str | None = None
    is_active: bool | None = None


class SeriesCreate(BaseModel):
    channel_id: int | None = None
    title: str
    premise: str = ""
    target_episodes: int = 12
    characters_json: list[Any] | dict[str, Any] = Field(default_factory=list)
    status: str = "active"


class SeriesUpdate(BaseModel):
    title: str | None = None
    premise: str | None = None
    target_episodes: int | None = None
    current_episode: int | None = None
    status: str | None = None
    characters_json: list[Any] | dict[str, Any] | None = None


class LoreCreate(BaseModel):
    series_id: int | None = None
    episode_ref: str = ""
    event_summary: str
    involved_characters_json: list[Any] | dict[str, Any] = Field(default_factory=list)


# ---------------------------------------------------------------- senaryo
class ScriptCreate(BaseModel):
    channel_id: int | None = None
    series_id: int | None = None
    pattern_id: int | None = None
    environment_id: int | None = None
    title: str
    seed_input: str = ""
    lead_character_id: int | None = None
    foil_character_id: int | None = None
    third_character_id: int | None = None
    target_duration_sec: int = 14


ScriptStatus = Literal["idea", "draft", "critic_approved", "ready", "archived"]


class ScriptUpdate(BaseModel):
    title: str | None = None
    seed_input: str | None = None
    shots_json: list[Any] | dict[str, Any] | None = None
    hook_0_2s: str | None = None
    hook_ab_variants_json: list[Any] | None = None
    hook_sharpness_score: float | None = None
    critic_score: float | None = None
    critic_feedback: str | None = None
    target_duration_sec: int | None = None
    words_per_sec_pace: float | None = None
    sfx_timeline_json: list[Any] | dict[str, Any] | None = None
    subtitle_style_json: dict[str, Any] | None = None
    caption_variants_json: list[Any] | dict[str, Any] | None = None
    video_prompt_9x16: str | None = None
    compliance_status: str | None = None
    compliance_notes: str | None = None
    is_sponsored: bool | None = None
    interactive_poll_question: str | None = None
    status: ScriptStatus | None = None
    pattern_id: int | None = None
    environment_id: int | None = None
    series_id: int | None = None
    lead_character_id: int | None = None
    foil_character_id: int | None = None
    third_character_id: int | None = None


class GenerateScriptRequest(BaseModel):
    channel_id: int | None = None
    series_id: int | None = None
    pattern_slug: str | None = None
    environment_id: int | None = None
    seed_input: str = ""
    target_duration_sec: int = 14
    auto_critic: bool = True


class HookVariantsRequest(BaseModel):
    count: int = 3


class BatchGenerateRequest(BaseModel):
    channel_id: int | None = None
    count: int = 14
    auto_schedule: bool = True
    start_days_ahead: int = 1


class ComplianceScanRequest(BaseModel):
    text: str | None = None


# ---------------------------------------------------------------- video
class RenderRequest(BaseModel):
    script_id: int
    provider: str | None = None


class CompilationRequest(BaseModel):
    channel_id: int | None = None
    series_id: int | None = None
    video_ids: list[int] = Field(default_factory=list)


class VideoUpdate(BaseModel):
    title: str | None = None
    is_backup_pool: bool | None = None
    production_status: str | None = None


# ---------------------------------------------------------------- kuyruk
class ScheduleCreate(BaseModel):
    video_id: int
    channel_id: int | None = None
    platform: str = "tiktok"
    scheduled_for: datetime | None = None
    slot_label: str = ""
    publish_mode: Literal["auto", "approval_required"] = "approval_required"
    priority_order: int = 0


class ScheduleUpdate(BaseModel):
    scheduled_for: datetime | None = None
    slot_label: str | None = None
    publish_mode: Literal["auto", "approval_required"] | None = None
    priority_order: int | None = None
    status: str | None = None


# ---------------------------------------------------------------- analitik
class CommentCreate(BaseModel):
    video_id: int | None = None
    author_handle: str = "@izleyici"
    comment_text: str
    likes_count: int = 0
    tag: str = "funny_quote"


class WinnerMultiplierRequest(BaseModel):
    video_id: int
    mode: Literal["sequel", "reply", "localize"] = "sequel"
    target_channel_id: int | None = None
    comment_id: int | None = None


# ---------------------------------------------------------------- ayarlar
class SettingsUpdate(BaseModel):
    values: dict[str, str | None]


class SeedResetRequest(BaseModel):
    mode: Literal["seed", "reset"] = "seed"
    confirm: bool = False


class TelegramTestRequest(BaseModel):
    text: str = "RoachLab test bildirimi 🪳"


# ---------------------------------------------------------------- asset vault
class AssetVaultCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    kind: str = "background"
    file_url: str = ""
    thumbnail_url: str = ""
    tags_json: list[Any] | dict[str, Any] = Field(default_factory=list)


class AssetVaultUpdate(BaseModel):
    name: str | None = None
    kind: str | None = None
    file_url: str | None = None
    thumbnail_url: str | None = None
    tags_json: list[Any] | dict[str, Any] | None = None


# ---------------------------------------------------------------- karakter ilişkisi
class RelationshipCreate(BaseModel):
    character_a_id: int
    character_b_id: int
    trust_score: float = 5.0
    hostility_score: float = 0.0
    last_event: str = ""


class RelationshipUpdate(BaseModel):
    trust_score: float | None = None
    hostility_score: float | None = None
    last_event: str | None = None
    season_arc_suggestion: str | None = None
