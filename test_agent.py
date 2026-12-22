import json
import time
from src.agent.graph import run_incident_agent

SCENARIOS = [
    ("Database Connection Failure", "data/db_failure.csv"),
    ("API Response-Time Degradation", "data/api_latency.csv"),
    ("Data Pipeline Failure", "data/pipeline_failure.csv"),
    ("False Alarm (Normal Logs)", "data/false_alarm.csv"),
]

if __name__ == "__main__":
    for title, path in SCENARIOS:
        print(f"\n{'=' * 60}")
        print(f"SCENARIO: {title} ({path})")
        print("=" * 60)

        for attempt in range(1, 4):
            try:
                report = run_incident_agent(log_file_path=path)
                print(json.dumps(report, indent=2))
                break
            except Exception as e:
                print(f"[Attempt {attempt}/3 failed]: {e}")
                if attempt < 3:
                    print("Waiting 5 seconds before retrying...")
                    time.sleep(5)
                else:
                    print(f"Skipped {path} after 3 attempts.")

        # Small pause between scenarios to avoid burst/503 spikes
        time.sleep(3)