import os

import pytest
from app import Proposal, Ticket, app, inspect_case
from fastapi.testclient import TestClient

case = Ticket(ticket="T-111", message="Cancel this order", events=["carrier_delay"])
client = TestClient(app)


def test_api():
    assert client.post("/route", json=case.model_dump()).json()["queue"] == "shipping"
    assert client.post("/route", json={"events": []}).status_code == 422


@pytest.mark.parametrize(
    "events",
    [[], ["carrier_delay", "delivered"], ["carrier_delay", "duplicate_charge"]],
)
def test_skip_ambiguous(events):
    assert (
        inspect_case(
            case.model_copy(update={"events": events}), lambda _: pytest.fail()
        )["queue"]
        == "review"
    )


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"route": "billing", "evidence": ["carrier_delay"], "summary": "wrong"},
        {"route": "shipping", "evidence": ["invented"], "summary": "wrong"},
    ],
)
def test_bad_plan(response):
    assert inspect_case(case, lambda _: response)["draft"] is None


def test_provider_outage():
    def fail(_):
        raise TimeoutError

    assert inspect_case(case, fail)["queue"] == "review"


def test_real_crew_with_fake_model():
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    os.environ["OTEL_SDK_DISABLED"] = "true"
    if not __import__("importlib.util").util.find_spec("crewai"):
        pytest.skip("Install requirements-crew.txt")
    from agents import make_crew
    from crewai import BaseLLM

    class Fake(BaseLLM):
        def __init__(self):
            super().__init__(model="fixture")

        def call(self, messages, **kwargs):
            return 'Final Answer: {"route":"shipping","evidence":["carrier_delay"],"summary":"Carrier reported delay."}'

    output = make_crew(Fake()).kickoff(inputs={"case": case.model_dump_json()})
    assert Proposal.model_validate(output.pydantic).route == "shipping"
