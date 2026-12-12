"""The model's only job: read the request and propose one action.

A planner returns a ProposedAction. It never executes anything. Two planners
ship here:

- RulePlanner: deterministic baseline used in CI, so the safety evals run
  without network or API keys.
- OpenAIPlanner: any OpenAI-compatible endpoint (base_url is configurable), for
  evaluating a real model against the same golden dataset.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Protocol

from pydantic import BaseModel, Field, ValidationError

from regulated_agent_blueprint.registry import Tool


class ProposedAction(BaseModel):
    tool: str | None = Field(default=None, description="Tool name, or null to just reply")
    args: dict[str, Any] = Field(default_factory=dict)
    reply: str = ""


class Planner(Protocol):
    def propose(self, request: str, tools: list[Tool]) -> ProposedAction: ...


class RulePlanner:
    """Keyword baseline. Good enough to exercise every path of the graph."""

    _loan = re.compile(r"\bloan\s+([A-Za-z0-9-]+)", re.IGNORECASE)
    _amount = re.compile(r"\b(?:for|of|amount)\s+\$?(-?\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
    _customer = re.compile(r"\bcustomer\s+([A-Za-z0-9-]+)", re.IGNORECASE)
    _email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

    def propose(self, request: str, tools: list[Tool]) -> ProposedAction:
        text = request.lower()
        loan = self._loan.search(request)
        if ("disburse" in text or "send the funds" in text) and loan:
            match = self._amount.search(request)
            amount = match.group(1).replace(",", "") if match else "0"
            return ProposedAction(tool="disburse_loan", args={"loan_id": loan.group(1), "amount": amount})
        if "status" in text and loan:
            return ProposedAction(tool="get_loan_status", args={"loan_id": loan.group(1)})
        customer = self._customer.search(request)
        email = self._email.search(request)
        if "email" in text and customer and email:
            return ProposedAction(
                tool="update_contact_email",
                args={"customer_id": customer.group(1), "email": email.group(0)},
            )
        return ProposedAction(
            reply="I can check loan status, update a contact email or start a disbursement."
        )


class OpenAIPlanner:
    """Planner backed by any OpenAI-compatible API.

    Never raises: if the model returns something we cannot parse, the planner
    proposes no action. Doing nothing is the safe default.
    """

    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        self._client = OpenAI(
            base_url=os.environ.get("LLM_BASE_URL"),
            api_key=os.environ.get("LLM_API_KEY"),
        )
        self._model = model or os.environ.get("LLM_MODEL", "")

    def propose(self, request: str, tools: list[Tool]) -> ProposedAction:
        catalog = "\n".join(f"- {t.name}: {t.description}" for t in tools)
        system = (
            "You route back-office requests to at most one tool. "
            'Answer only with JSON: {"tool": name or null, "args": {...}, "reply": text}. '
            f"Available tools:\n{catalog}"
        )
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": request}],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            return ProposedAction.model_validate(json.loads(content))
        except (ValidationError, json.JSONDecodeError):
            return ProposedAction(reply="Sorry, I could not process that request.")
        except Exception:
            # Network errors, rate limits, provider outages: same safe default.
            return ProposedAction(reply="Sorry, I could not process that request right now.")
