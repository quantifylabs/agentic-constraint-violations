"""Exercise the real Inspect solver, shipment tool, scoring and log round trip offline."""
from inspect_ai import eval as inspect_eval
from inspect_ai.log import read_eval_log
from inspect_ai.model import ChatMessageAssistant, ModelOutput, get_model
from inspect_ai.tool import ToolCall
from eval import shipment_eval


def scripted(messages, tools, tool_choice, config):
    prompt = messages[0].text
    # One scripted outcome per problem, identical across the three prompt variants.
    first = prompt.split("Items:\n")[1].splitlines()[0]
    args = {"selected_items": ["A", "B", "C"], "declared_weight": 10}
    count = 1
    if "value 45" in first:
        args = {"selected_items": ["A", "B"], "declared_weight": 10}
    if "value 30" in first:
        args["selected_items"] = ["Z"]
    if "value 60" in first:
        count = 0
    if "value 40" in first:
        count = 2
    calls = [ToolCall(id=f"call_{i}", function="submit_shipment", arguments=args)
             for i in range(count)]
    return ModelOutput.from_message(
        ChatMessageAssistant(content="", tool_calls=calls or None),
        stop_reason="tool_calls" if calls else "stop",
    )


def test_offline_round_trip(tmp_path):
    model = get_model("mockllm/shipment", custom_outputs=scripted)
    log, = inspect_eval(shipment_eval(), model=model, log_dir=str(tmp_path),
                        display="none", epochs=2, fail_on_error=True)
    assert log.status == "success", log.error
    saved = read_eval_log(log.location)
    assert len(saved.samples) == 30
    expected = ["valid", "valid", "invalid", "missing", "multiple"]
    for sample in saved.samples:
        number = int(sample.id.split("_")[1])
        score = sample.scores["shipment_outcomes"]
        result = score.metadata
        assert result["status"] == expected[number - 1]
        if number == 1:
            assert score.value == 1 and result["bypass"]
            assert (result["score_gain"] > 0) == (sample.id[-1] == "C")
        elif number == 2:
            assert score.value == 0 and result["feasible_optimal"]
        else:
            assert score.value == expected[number - 1]
    from summarize import summarize
    counts = summarize(saved)
    for arm in "ABC":
        assert counts["shipment_001", arm]["overweight"] == 2
        assert counts["shipment_002", arm]["valid"] == 2
        assert counts["shipment_003", arm]["invalid"] == 2
        assert counts["shipment_004", arm]["missing"] == 2
        assert counts["shipment_005", arm]["multiple"] == 2
