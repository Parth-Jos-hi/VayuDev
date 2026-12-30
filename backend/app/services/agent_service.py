from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.agents.tool_registry import build_tool_registry, openai_tool_definitions
from app.clients.llm import OpenAICompatibleLLMClient
from app.core.config import settings
from app.core.exceptions import AuthenticationError, ExternalServiceError
from app.schemas.agent import AgentEvidence, AgentRequest, AgentResponse


SYSTEM_PROMPT = (
    "You are VayuDev's grounded backend assistant. Use only the registered tools "
    "and returned data. Never invent coordinates, venues, measurements, AQI, routes "
    "or exposure values. If required information is missing, ask a concise question. "
    "Clearly state uncertainty and limitations."
)


def run_agent(db: Session, request: AgentRequest) -> AgentResponse:
    registry = build_tool_registry(db)
    tools_used = []
    evidence = []
    limitations = []

    if settings.llm_api_key is None:
        return AgentResponse(
            answer="The agent cannot call tools because LLM_API_KEY is not configured.",
            tools_used=[],
            evidence=[],
            limitations=[
                "Configure an OpenAI-compatible provider through LLM_API_KEY and LLM_BASE_URL.",
                "No external LLM or backend tool result was invented.",
            ],
            executed_at=datetime.now(timezone.utc),
        )

    client = OpenAICompatibleLLMClient()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": request.message},
    ]
    try:
        for _ in range(settings.llm_max_tool_calls):
            response = client.chat(messages, openai_tool_definitions(registry))
            choice = response.get("choices", [{}])[0]
            message = choice.get("message", {})
            tool_calls = message.get("tool_calls") or []
            if not tool_calls:
                answer = message.get("content")
                if not isinstance(answer, str) or not answer.strip():
                    answer = "The LLM returned no usable answer."
                    limitations.append("The provider returned an empty final response.")
                return AgentResponse(
                    answer=answer,
                    tools_used=list(dict.fromkeys(tools_used)),
                    evidence=evidence,
                    limitations=limitations,
                    executed_at=datetime.now(timezone.utc),
                )

            messages.append(message)
            for tool_call in tool_calls:
                function = tool_call.get("function") or {}
                name = function.get("name")
                raw_arguments = function.get("arguments", "{}")
                tool = registry.get(name)
                if tool is None:
                    result = {"error": f"Unknown tool: {name}"}
                else:
                    try:
                        import json
                        arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
                        validated = tool.argument_model.model_validate(arguments)
                        result = tool.executor(validated)
                        tools_used.append(name)
                        if hasattr(result, "model_dump"):
                            result_data = result.model_dump(mode="json")
                        elif isinstance(result, list):
                            result_data = {
                                "items": [
                                    item.model_dump(mode="json") if hasattr(item, "model_dump") else item
                                    for item in result
                                ]
                            }
                        else:
                            result_data = dict(result)
                        evidence.append(AgentEvidence(tool=name, data=result_data))
                    except (ValidationError, LookupError, ValueError) as error:
                        result = {"error": str(error)}
                    except ExternalServiceError as error:
                        result = {"error": str(error)}
                        limitations.append(f"{name} could not complete: {error}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.get("id"),
                    "content": (
                        result if isinstance(result, str)
                        else __import__("json").dumps(result, default=str)
                    ),
                })

        limitations.append("Maximum tool-call limit reached; the final answer may be incomplete.")
        return AgentResponse(
            answer="I reached the controlled tool-call limit before completing the request.",
            tools_used=list(dict.fromkeys(tools_used)),
            evidence=evidence,
            limitations=limitations,
            executed_at=datetime.now(timezone.utc),
        )
    except AuthenticationError as error:
        return AgentResponse(
            answer="The agent could not authenticate with the configured LLM provider.",
            limitations=[str(error)],
            executed_at=datetime.now(timezone.utc),
        )
    except ExternalServiceError as error:
        return AgentResponse(
            answer="The agent could not complete the request because the LLM provider failed.",
            tools_used=list(dict.fromkeys(tools_used)),
            evidence=evidence,
            limitations=[str(error)],
            executed_at=datetime.now(timezone.utc),
        )
    finally:
        client.close()
