import json
from src.agent.graph import run_incident_agent

if __name__ == "__main__":
    print("Running Level 1 Incident Intelligence Agent on data/db_failure.csv...\n")

    report = run_incident_agent(log_file_path="data/db_failure.csv")

    print("=== FINAL LEVEL 1 INCIDENT REPORT ===")
    print(json.dumps(report, indent=2))