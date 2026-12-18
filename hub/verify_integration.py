"""Verify the live hub against the real A1 API using simulated action requests.

Run with the A1 server on 8001 and the hub on 8000:
    python hub/verify_integration.py

This does not connect to or simulate the physical board. Evidence is written to a
new JSON file and existing evidence is never overwritten.
"""
import argparse
import datetime
import json
import math
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = [
    ("visitor", "gesture:wave"),
    ("ring", "word:go"),
    ("visitor", "gesture:knock"),
    ("message", "word:on"),
    ("dnd", "gesture:tilt"),
    ("ring", "word:go"),
    ("message", "word:on"),
    ("urgent", "gesture:shake"),
    ("dnd", "gesture:tilt"),
    ("cancel", "word:off"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub-url", default="http://127.0.0.1:8000")
    parser.add_argument("--a1-url", default="http://127.0.0.1:8001")
    parser.add_argument("--output", type=Path, default=ROOT / "hub_simulated_api_test.json")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing evidence: {args.output}")

    truth = json.loads((ROOT / "scene_22_truth.json").read_text(encoding="utf-8"))
    session = requests.Session()
    health = session.get(f"{args.hub_url}/health", timeout=5).json()
    if health.get("a1") != args.a1_url:
        raise SystemExit(f"Hub is not configured for the requested A1 server: {health.get('a1')}")
    start = session.post(
        f"{args.hub_url}/start",
        json={"team": 22, "status": truth["status"], "seconds": truth["seconds"]},
        timeout=10,
    )
    start.raise_for_status()
    start_result = start.json()
    if not start_result.get("battery_ok"):
        raise SystemExit(f"A1 model was not available: {start_result}")

    results = []
    for index, (action, cause) in enumerate(ACTIONS, start=1):
        response = session.post(
            f"{args.hub_url}/event",
            json={"team": 22, "t": float(index), "action": action, "cause": cause},
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result.get("days_left"), (int, float)) or not math.isfinite(result["days_left"]):
            raise AssertionError(f"{action} did not receive a real battery estimate: {result}")
        if result.get("battery_source") != f"A1 server {args.a1_url}":
            raise AssertionError(f"{action} used a non-A1 battery source: {result}")
        if result.get("reply_source") != "template":
            raise AssertionError(f"{action} did not use the deterministic template: {result}")
        results.append({"action": action, "cause": cause, **result})

    log_response = session.get(f"{args.hub_url}/log", timeout=5)
    log_response.raise_for_status()
    log = log_response.json()
    checks = {
        "real_a1_estimate_for_every_action": all(
            r["battery_source"] == f"A1 server {args.a1_url}"
            and isinstance(r["days_left"], (int, float))
            and math.isfinite(r["days_left"])
            for r in results
        ),
        "deterministic_template_for_every_action": all(r["reply_source"] == "template" for r in results),
        "visitors_counted": log["visitors"] == 2,
        "appropriate_replies": all(
            phrase in results[index]["reply"]
            for index, phrase in (
                (0, "at the door"),
                (1, "come to the door"),
                (2, "at the door"),
                (3, "leave a message"),
                (4, "ON"),
                (5, "ring is held"),
                (6, "message is held"),
                (7, "Urgent alert"),
                (8, "OFF"),
                (9, "cancelled"),
            )
        ),
        "dnd_held_ring": results[5]["notified"] is False and "ring is held" in results[5]["reply"],
        "dnd_held_message": results[6]["notified"] is False and "message is held" in results[6]["reply"],
        "urgent_bypassed_dnd": (
            results[7]["dnd"] is True
            and results[7]["notified"] is True
            and "made the shake gesture" in results[7]["reply"]
        ),
        "dnd_deactivated": results[8]["dnd"] is False and "OFF" in results[8]["reply"],
        "final_state_and_counts": log["dnd"] is False and log["held"] == 2 and log["counts"]["urgent"] == 1,
    }
    if not all(checks.values()):
        raise AssertionError(f"Integration checks failed: {checks}")

    evidence = {
        "test_type": "simulated_api",
        "hardware_accessed": False,
        "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "team": 22,
        "hub_url": args.hub_url,
        "a1_url": args.a1_url,
        "mock_predictions_enabled": False,
        "reply_mode": "HUB_LM=none deterministic templates",
        "start": start_result,
        "checks": checks,
        "actions": results,
        "final_log": log,
    }
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {sum(checks.values())}/{len(checks)} simulated API checks")
    print(f"Saved evidence: {args.output}")


if __name__ == "__main__":
    main()
