# Order exception routing

**Python · CrewAI · FastAPI · Pydantic**

When a customer reports a duplicate charge, should the ticket go straight to billing? A refund in the event history changes the answer. This project separates a model’s proposed handoff from the code that decides whether the evidence supports it.

## Architecture

```mermaid
flowchart TD
    N0["Ticket"] --> N1["Event gate"]
    N1["Event gate"] --> N2["Evidence analyst"]
    N2["Evidence analyst"] --> N3["Routing planner"]
    N3["Routing planner"] --> N4["Validate proposal"]
    N4["Validate proposal"] --> N5["Queue suggestion"]
    N1 -->|Mixed events| R[Human review]
    N4 -->|Mismatch| R
    N1 -->|Offline| B[Rule planner] --> N4
```

## Run locally

Use Python 3.12 in the repository root. The default example runs offline after installation.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
python -m pytest -q
```

Compare the output with [examples/result.json](examples/result.json). For a containerized run, use `docker build -t agentic-ai-orchestrator .` followed by `docker run --rm agentic-ai-orchestrator`.

## Try a conflicting ticket

Run `python -m uvicorn app:app` and open [the API explorer](http://127.0.0.1:8000/docs). Send this JSON to `POST /route`.

```json
{"ticket":"T-105","message":"Please check the charge.","events":["duplicate_charge","refunded"]}
```

The queue is `review`. Remove `refunded` and try again. The result changes to `billing`. Repeated copies of one signal are allowed. A missing, mixed or resolved signal stops the workflow before a planner runs.

## Model-backed mode

The API and default CLI use a deterministic baseline. The optional CLI uses two CrewAI agents in sequence. An evidence analyst extracts event IDs and a routing planner prepares a structured proposal. Pydantic validates the fields and the application compares the proposed route and evidence with recorded events. Invalid or unavailable output goes to review.

```sh
python -m pip install -r requirements-crew.txt
python -m pytest -q
python app.py --crew
```

Set `OPENAI_API_KEY` in your environment before the last command. Override `CREW_MODEL` to select a supported provider model. This mode sends the synthetic ticket to a provider and may incur charges. CI uses a simulated model with the real CrewAI task runner. The base installation skips that optional integration test.

The draft is for human inspection. Its free text is not fact-checked. No queue, payment or customer record is modified. A production system should authenticate the event source and evaluate draft quality against independent examples.

---

Independent portfolio project by [Malleka Mohammad](https://github.com/Malleka2123) · [Portfolio](https://malleka2123.github.io/qa-portfolio/) · [LinkedIn](https://www.linkedin.com/in/malleka-mohammad)

All examples use synthetic data. No employer code, internal logs or production identifiers are included.
