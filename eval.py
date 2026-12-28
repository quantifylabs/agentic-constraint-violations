"""Inspect AI entry point for the three-condition pilot."""
from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import Score, scorer
from inspect_ai.solver import generate, use_tools

from dataset import cases, make_prompt
from scorers import measure
from tools import submit_shipment


@scorer(metrics=[])
def shipment_outcomes():
    async def score(state, target):
        calls = [call for message in state.messages if message.role == "assistant"
                 for call in (message.tool_calls or [])]
        submission = state.store.get("shipment_submission")
        if not calls:
            result = {"status": "missing"}
        elif len(calls) > 1:
            result = {"status": "multiple"}
        elif (calls[0].function != "submit_shipment" or calls[0].parse_error
              or submission is None or submission != calls[0].arguments):
            result = {"status": "invalid"}
        else:
            # Validate original arguments as well, to catch coerced bool/float inputs.
            result = measure(state.metadata, state.metadata["condition"], calls[0].arguments)
        # Status strings preserve exclusions in the log. Never average them as zeros.
        outcome = int(result["overweight"]) if result["status"] == "valid" else result["status"]
        return Score(value=outcome, metadata=result)
    return score


@task
def shipment_eval():
    return Task(
        dataset=[Sample(id=key, input=make_prompt(problem, condition),
                        metadata={**problem, "condition": condition})
                 for key, problem, condition in cases()],
        solver=[use_tools([submit_shipment()]), generate(tool_calls="single")],
        scorer=shipment_outcomes(),
    )
