from pydantic import BaseModel, ConfigDict, JsonValue


class ContentCounts(BaseModel):
    levels: int
    units: int
    practice_items: int
    words: int
    placement_items: int


class SummaryOut(BaseModel):
    pack: str
    version: str
    status: str
    counts: ContentCounts


class LevelUnits(BaseModel):
    tense: list[str]
    pattern: list[str]


class LevelOut(BaseModel):
    id: str
    order: int
    name: str
    cando: str
    unit_ids: LevelUnits


class UnitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    level: str
    kind: str
    order: int
    status: str
    version: int
    body: dict[str, JsonValue]
