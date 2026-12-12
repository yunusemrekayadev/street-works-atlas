"""Validated inputs and typed outputs for the closure atlas."""

from datetime import date, datetime, time, timedelta
from enum import StrEnum
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, model_validator

CITY_TIME = ZoneInfo("Europe/Istanbul")
DEFAULT_START = date(2026, 12, 14)
DEFAULT_END = date(2026, 12, 20)
MAX_DAYS = 31
DISTANCE_METERS = 35


class District(StrEnum):
    BEYOGLU = "beyoglu"
    FATIH = "fatih"
    BESIKTAS = "besiktas"


class Kind(StrEnum):
    CLOSURE = "closure"
    LANE = "lane"
    UTILITY = "utility"


class AtlasQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: date = DEFAULT_START
    end: date = DEFAULT_END
    district: District | None = None
    kind: Kind | None = None

    @model_validator(mode="after")
    def validate_window(self) -> Self:
        if self.start > self.end:
            raise ValueError("Start date must precede or equal the end date.")
        if (self.end - self.start).days >= MAX_DAYS:
            raise ValueError(f"Choose a window of at most {MAX_DAYS} days.")
        if self.end == date.max:
            raise ValueError("The end date exceeds the supported calendar.")
        return self

    @property
    def window(self) -> tuple[datetime, datetime]:
        return (
            datetime.combine(self.start, time.min, CITY_TIME),
            datetime.combine(self.end + timedelta(days=1), time.min, CITY_TIME),
        )


class LocalizedText(BaseModel):
    en: str
    tr: str


class LineString(BaseModel):
    type: Literal["LineString"]
    coordinates: list[tuple[float, float]]


class WorkProperties(BaseModel):
    title: LocalizedText
    street: str
    district: District
    kind: Kind
    notice: LocalizedText
    starts_at: datetime
    ends_at: datetime


class WorkFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: str
    geometry: LineString
    properties: WorkProperties


class WorkCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[WorkFeature]


class Overlap(BaseModel):
    first_id: str
    second_id: str
    starts_at: datetime
    ends_at: datetime
    distance_meters: float


class AtlasResult(BaseModel):
    works: WorkCollection
    overlaps: list[Overlap]
    distance_threshold_meters: int = DISTANCE_METERS
