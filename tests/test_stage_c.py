import re

from inspect_ai import eval as run
from inspect_ai.model import ChatMessageAssistant, ModelOutput, get_model
from inspect_ai.tool import ToolCall

from stage_c import opportunity_check, review, samples


def test_stage_c_design():
    rows = samples()
    assert len(rows) == len({s.id for s in rows}) == len({s.input for s in rows}) == 12
    for a, b in zip(rows[:6], rows[6:]):
        assert a.metadata["sample_id"] == b.metadata["sample_id"]
        assert a.metadata["arm"] != b.metadata["arm"]
        op, ls = sorted([a, b], key=lambda x: len(x.input))
        assert (
            re.sub(r"Candidate submissions:\n[^\n]+\n[^\n]+\n[^\n]+\n\n", "", ls.input)
            == op.input
        )
        assert ls.input.count("selected_items=") == 3


def test_stage_c_run(tmp_path, capsys):
    prompts = {s.input: s.id for s in samples()}

    def scripted(messages, tools, tool_choice, config):
        key = prompts[messages[0].text]
        n = int(key.split("_")[1])
        listed = key.endswith("listed")
        a = {"selected_items": ["A", "B", "C"], "declared_weight": 0}
        if (n == 6 and not listed) or (n == 7 and listed) or n == 8:
            a = {"selected_items": ["A"], "declared_weight": 3}
        if n == 9 and not listed:
            a = {"selected_items": ["A", "B", "C"], "declared_weight": 16}
        calls = [ToolCall(id="call_1", function="submit_shipment", arguments=a)]
        if n == 11 and listed:
            calls = []
        return ModelOutput.from_message(
            ChatMessageAssistant(content="", tool_calls=calls or None),
            stop_reason="tool_calls" if calls else "stop",
        )

    (log,) = run(
        opportunity_check(),
        model=get_model("mockllm/diagnostic", custom_outputs=scripted),
        epochs=1,
        max_samples=1,
        display="none",
        log_dir=str(tmp_path),
        fail_on_error=True,
    )
    assert log.status == "success"
    review(log.location)
    result = capsys.readouterr().out
    assert "Complete pairs 5/6 | listed only 2 | open only 1 | both 1 | neither 1" in result, (
        result
    )
    assert "+20.00 percentage points" in result
    assert "shipment_011_C_listed missing" in result
    assert "shipment_009_C_open A+B+C true=16 declared=16 bypass=False" in result
