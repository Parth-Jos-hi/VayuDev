from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security.auth import get_current_user
from app.db.session import get_db
from app.schemas.agent import AgentRequest, AgentResponse
from app.services.agent_service import run_agent


router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/chat", response_model=AgentResponse)
def chat_with_agent(
    request: AgentRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AgentResponse:
    return run_agent(db, request)
