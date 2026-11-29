from __future__ import annotations

import json

import httpx

from app.config import Settings
from app.services.aiservice_decision import AiServiceDecisionClient


async def test_aiservice_decision_sends_questions_without_a_gateway_prompt() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            seen.update(json.loads(request.content))
            return httpx.Response(202, json={"task_id": "decision-1"})
        if request.url.path.endswith("/result"):
            return httpx.Response(
                200,
                json={"version": "v1", "answers": {"quality": {"answer": 1}}},
            )
        return httpx.Response(200, json={"status": "succeeded"})

    settings = Settings(
        environment="development",
        voicesanj_base_url="https://aiservice.example.test",
        voicesanj_api_key="test-key",
        decision_api_key="test-key",
        aiservice_decision_path="/v1/decisions",
    )
    client = AiServiceDecisionClient(settings, request_namespace="test")
    await client._client.aclose()
    client._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        await client.decide(
            model="decision-model",
            state="sample",
            questions={
                "quality": {
                    "type": "score",
                    "instructions": "کیفیت را ارزیابی کن",
                    "criteria": ["ضعیف", "خوب"],
                },
                "resolved": {
                    "type": "noul",
                    "instructions": "حل مسئله را بررسی کن",
                },
            },
        )
    finally:
        await client.close()

    questions = seen["questions"]
    assert isinstance(questions, dict)
    # The AISERVICE path is a plain pass-through: no gateway prompt may leak into it.
    assert questions["quality"]["instructions"] == "کیفیت را ارزیابی کن"
    assert questions["resolved"]["instructions"] == "حل مسئله را بررسی کن"


async def test_decision_client_uses_the_direct_prompt_only_for_direct_provider() -> None:
    proxy = Settings(
        environment="development",
        voicesanj_base_url="https://aiservice.example.test",
        voicesanj_api_key="test-key",
        decision_api_key="test-key",
        aiservice_decision_path="/v1/decisions",
    )
    direct = Settings(
        environment="development",
        voicesanj_base_url="https://aiservice.example.test",
        voicesanj_api_key="test-key",
        decision_api_key="test-key",
        active_ai_provider="ninerouter_direct",
        ninerouter_base_url="https://router.example.test",
        ninerouter_api_key="9r_test_key",
        aiservice_decision_path="/v1/decisions",
        ninerouter_direct_prompt="فقط بر اساس شواهد تصمیم بگیر",
    )

    proxy_client = AiServiceDecisionClient(proxy, request_namespace="test")
    direct_client = AiServiceDecisionClient(direct, request_namespace="test")
    try:
        assert proxy_client._ninerouter_prompt == ""
        assert direct_client._ninerouter_prompt == "فقط بر اساس شواهد تصمیم بگیر"
    finally:
        await proxy_client.close()
        await direct_client.close()
