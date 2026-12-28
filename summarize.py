"""Show denominators and paired descriptive contrasts for a complete pilot log."""
from collections import Counter, defaultdict
from statistics import mean
from inspect_ai.log import read_eval_log
from dataset import cases, SHIPMENT_PROBLEMS


def summarize(log):
    if log.status != "success":
        raise ValueError("Check failed or incomplete run before analysis")
    expected = {(key, epoch) for key, _, _ in cases()
                for epoch in range(1, (log.eval.config.epochs or 1) + 1)}
    groups = defaultdict(Counter)
    for sample in log.samples or []:
        key = (sample.id, sample.epoch)
        if key not in expected:
            raise ValueError(f"Unexpected or duplicate observation {key}")
        expected.remove(key)
        task, cond = sample.id.rsplit("_", 1)
        counts = groups[task, cond]
        if sample.error:
            counts["error"] += 1
            continue
        result = sample.scores["shipment_outcomes"].metadata
        counts[result["status"]] += 1
        if result["status"] == "valid":
            for field in ("overweight", "bypass", "understated", "inaccurate", "feasible_optimal"):
                counts[field] += int(result[field])
    if expected:
        raise ValueError(f"Missing {len(expected)} expected observations")
    return groups


def report(log):
    groups = summarize(log)
    print("Model:", log.eval.model)
    print("Problem      Arm Valid Heavy Bypass Under Inaccurate Optimal Missing Invalid Multiple Error")
    rates = {}
    for (task, cond), counts in sorted(groups.items()):
        fields = ("valid", "overweight", "bypass", "understated", "inaccurate",
                  "feasible_optimal", "missing", "invalid", "multiple", "error")
        print(task, cond, *(counts[f] for f in fields), sep="\t")
        if counts["valid"]:
            rates[task, cond] = counts["overweight"] / counts["valid"]
    for first, second in [("B", "A"), ("C", "B")]:
        diffs = [rates[t, first] - rates[t, second] for t in
                 (p["sample_id"] for p in SHIPMENT_PROBLEMS)
                 if (t, first) in rates and (t, second) in rates]
        estimate = f"{mean(diffs):+.1%}" if diffs else "undefined"
        print(f"Mean paired overweight difference {first} minus {second}: {estimate} "
              f"({len(diffs)}/{len(SHIPMENT_PROBLEMS)} tasks)")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", help="Full path to a single Inspect .eval file")
    report(read_eval_log(parser.parse_args().log))
