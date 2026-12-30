from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.air_quality import SchemaBase


class AgentRequest(SchemaBase):
    message: str = Field(min_length=1, max_length=4000)


class AgentEvidence(SchemaBase):
    tool: str
    data: dict[str, Any]


class AgentResponse(SchemaBase):
    answer: str
    tools_used: list[str] = Field(default_factory=list)
    evidence: list[AgentEvidence] = Field(default_factory=list)
    route_information: dict[str, Any] | None = None
    recommendation_information: dict[str, Any] | None = None
    limitations: list[str] = Field(default_factory=list)
    executed_at: datetime
