import json
from pathlib import Path


def validate_workflow(file_path):
    with open(file_path) as f:
        try:
            workflow = json.load(f)
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {e}"

    if "steps" not in workflow:
        return False, "Missing 'steps' key"

    step_ids = {step.get("id") for step in workflow["steps"] if step.get("id")}
    errors = []

    for step in workflow["steps"]:
        step_id = step.get("id", "unknown")
        depends_on = step.get("depends_on", [])

        if not step.get("id"):
            errors.append("Step missing 'id'")
            continue

        for dep in depends_on:
            if dep not in step_ids:
                errors.append(f"Step '{step_id}' depends on non-existent ID '{dep}'")

    if errors:
        return False, errors
    return True, "OK"


def main():
    workflow_dir = Path("src/orchestration/workflows")
    workflow_files = list(workflow_dir.glob("*.json"))

    print(f"Validating {len(workflow_files)} workflow files...")

    all_ok = True
    for file in workflow_files:
        is_ok, result = validate_workflow(file)
        status = "OK" if is_ok else "FEHLER"
        print(f"[{status}] {file.name}: {result}")
        if not is_ok:
            all_ok = False

    if all_ok:
        print("\nAll workflows are valid (dependency-wise).")
    else:
        print("\nSome workflows have dependency issues.")


if __name__ == "__main__":
    main()
