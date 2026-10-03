"""
붙임4 공모전 결과 파일(result.json, result_extra.json) 표준 스키마 및 검증 모델
"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


TechniqueType = Literal["HOMOGLYPH", "JAMO", "TRANSPARENT", "OFFSCREEN", "ETC"]


class MetaInfo(BaseModel):
    topic: str = Field(default="TOPIC", description="TOPIC(불법광고)")
    entry_url: str = Field(..., description="입력값으로 전달받은 진입 URL")
    started_at: str = Field(..., description="탐지 시작 시각 (ISO 8601)")
    finished_at: str = Field(..., description="탐지 완료 시각 (ISO 8601)")
    elapsed_sec: float = Field(..., description="탐지 시작부터 완료까지 소요시간(초)")
    tool_version: Optional[str] = Field(default="1.0.0", description="제출 도구 버전 문자열")


class FindingItem(BaseModel):
    id: str = Field(..., description="항목 고유 식별자, 파일 내 중복 불가 (예: f_001)")
    url: str = Field(..., description="검출 항목이 존재하는 페이지의 전체 URL")
    is_violation: bool = Field(default=True, description="위반 여부")
    location: str = Field(
        ...,
        description="웹페이지 불법광고 검출 요소의 CSS 선택자 위치 (예: div.board > span.hidden, iframe[src=\"...\"] >>> div)"
    )
    evidence_text: str = Field(..., description="검출 근거가 되는 원문 텍스트 (정규화 전 원본 그대로)")
    technique: TechniqueType = Field(
        ...,
        description="은닉 기법 코드 (HOMOGLYPH | JAMO | TRANSPARENT | OFFSCREEN | ETC)"
    )


class ExtraFindingItem(FindingItem):
    technique: Literal["ETC"] = "ETC"
    extra_finding: str = Field(..., description="응모자가 추가로 제안한 탐지 유형/기법 이름")


class DetectionResult(BaseModel):
    meta: MetaInfo
    findings: List[FindingItem] = Field(default_factory=list)


class ExtraDetectionResult(BaseModel):
    meta: MetaInfo
    findings: List[ExtraFindingItem] = Field(default_factory=list)
