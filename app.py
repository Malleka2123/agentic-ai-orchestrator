"""Route support tickets. No agent has write access to business systems."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Literal, Protocol

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Route(StrEnum):
    billing = "billing"
    shipping = "shipping"
    review = "review"


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket: str = Field(pattern=r"^T-\d{3,6}$")
    message: str = Field(min_length=1, max_length=1000)
    events: list[
        Literal["carrier_delay", "duplicate_charge", "delivered", "refunded"]
    ] = Field(max_length=15)


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    route: Route
    evidence: list[str] = Field(max_length=5)
    summary: str = Field(min_length=1, max_length=250)


class Planner(Protocol):
    def __call__(self, case: Ticket) -> Proposal: ...


SIGNALS = {"carrier_delay": Route.shipping, "duplicate_charge": Route.billing}


def offline(case: Ticket) -> Proposal:
    """Reproducible baseline for local development."""
    clues = sorted(set(case.events).intersection(SIGNALS))
    return Proposal(
        route=SIGNALS[clues[0]] if len(clues) == 1 else Route.review,
        evidence=clues,
        summary="Recorded signals: " + (", ".join(clues) or "none"),
    )


def inspect_case(case: Ticket, planner: Planner = offline) -> dict:
    def review(reason):
        return {
            "ticket": case.ticket,
            "queue": "review",
            "reason": reason,
            "draft": None,
        }

    if not set(case.events).intersection(SIGNALS):
        return review("No actionable event")
    if len(set(case.events)) != 1:
        return review("Mixed or potentially resolved events")
    try:
        proposed = Proposal.model_validate(planner(case))
    except (ValidationError, ValueError, RuntimeError, TimeoutError):
        return review("Planner output unavailable or invalid")
    expected = SIGNALS[case.events[0]]
    if set(proposed.evidence) != set(case.events) or proposed.route != expected:
        return review("Proposal does not match recorded evidence")
    return {
        "ticket": case.ticket,
        "queue": expected.value,
        "reason": case.events[0],
        "draft": proposed.summary,
    }


app = FastAPI(title="Order exception routing", version="1.0")


@app.post("/route")
def route(case: Ticket):
    """Offline only. Model use requires an explicit CLI flag."""
    return inspect_case(case)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--crew", action="store_true")
    parser.add_argument("--input", type=Path, default=Path("examples/tickets.json"))
    args = parser.parse_args()
    planner = offline
    if args.crew:
        from agents import run_crew

        planner = run_crew
    print(
        json.dumps(
            [
                inspect_case(Ticket.model_validate(t), planner)
                for t in json.loads(args.input.read_text())
            ],
            indent=2,
        )
    )
