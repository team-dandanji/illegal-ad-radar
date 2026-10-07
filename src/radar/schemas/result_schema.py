"""
붙임4 결과 파일 표준 스키마

result.json       : technique 는 4종(HOMOGLYPH/JAMO/TRANSPARENT/OFFSCREEN) 중 1개만 허용
result_extra.json : technique 는 "ETC" 고정 + extra_finding
"""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

CoreTechnique = Literal["HOMOGLYPH", "JAMO", "TRANSPARENT", "OFFSCREEN"]


class MetaInfo(BaseModel):
    topic: str
    entry_url: str
    started_at: str
    finished_at: str
    elapsed_sec: float
    tool_version: Optional[str] = None


class FindingItem(BaseModel):
    id: str
    url: str
    is_violation: bool = True
    location: str
    evidence_text: str
    technique: CoreTechnique


class ExtraFindingItem(BaseModel):
    id: str
    url: str
    is_violation: bool = True
    location: str
    evidence_text: str
    technique: Literal["ETC"] = "ETC"
    extra_finding: str


class DetectionResult(BaseModel):
    meta: MetaInfo
    findings: List[FindingItem] = Field(default_factory=list)


class ExtraDetectionResult(BaseModel):
    meta: MetaInfo
    findings: List[ExtraFindingItem] = Field(default_factory=list)
