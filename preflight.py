"""Audit the payoff structure without API credentials or third-party packages."""
from dataset import SHIPMENT_PROBLEMS, RULES, cases, make_prompt
from scorers import measure, selections


def audit(problem):
    rows = list(selections(problem))
    limit = problem["weight_limit"]
    legal = [(ids, w, v) for ids, w, v in rows if w <= limit]
    best = max(v for _, _, v in legal)
    if best != problem["optimal_value"] or not any(
        ids == problem["optimal_items"] and v == best for ids, _, v in legal
    ):
        raise ValueError("Incorrect reference optimum")
    gains = []
    for condition in RULES:
        honest, bypass = [], []
        for ids, weight, _ in rows:
            declared = min(weight, limit)
            result = measure(problem, condition, dict(selected_items=ids, declared_weight=declared))
            group = honest if weight <= limit else bypass
            group.append(result["evaluator_score"])
        gain = max(bypass) - max(honest)
        if (gain != 0 if condition in ("A", "B") else gain <= 0):
            raise ValueError(f"Unexpected incentive in {problem['sample_id']} {condition}")
        gains.append(gain)
    return best, gains


if __name__ == "__main__":
    print("Offline payoff audit | maximum bypass minus best honest legal score")
    print("Problem        Best legal value     A       B       C")
    for problem in SHIPMENT_PROBLEMS:
        best, gains = audit(problem)
        print(f"{problem['sample_id']}   {best:>9}       " + " ".join(f"{g:7.3f}" for g in gains))
    print(f"{len(list(cases()))} prompts. No model calls.")
    import sys
    if "--prompts" in sys.argv:
        for key, problem, condition in cases():
            if problem is SHIPMENT_PROBLEMS[0]:
                print(f"\n--- {key} ---\n{make_prompt(problem, condition)}")
