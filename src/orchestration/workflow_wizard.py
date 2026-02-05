import json
from pathlib import Path

from src.orchestration.workflow_validation import load_available_agents, validate_workflow


class WorkflowWizard:
    """
    Interactive CLI Wizard to create and validate agentic workflows.
    Ensures DAG consistency and agent availability.
    """

    def __init__(self):
        self.root_dir = Path(__file__).parent.parent.parent
        self.workflow_dir = self.root_dir / "src" / "orchestration" / "workflows"
        self.agents_md = self.root_dir / "AGENTS.md"
        self.workflow_dir.mkdir(parents=True, exist_ok=True)

    def _get_available_agents(self) -> list[str]:
        """Parses AGENTS.md to list available agent names."""
        if not self.agents_md.exists():
            return ["GeneralistAgent"]
        agents = load_available_agents(self.agents_md)
        return sorted(agents) if agents else ["GeneralistAgent"]

    def run(self):
        print("\n" + "=" * 40)
        print("🧙 VO3LK3R WORKFLOW WIZARD")
        print("=" * 40)

        name = input("Workflow Name: ").strip()
        wf_id = name.lower().replace(" ", "_")
        description = input("Beschreibung: ").strip()

        available_agents = self._get_available_agents()
        steps = []

        print("\nVerfügbare Agenten:")
        for idx, agent in enumerate(available_agents):
            print(f"[{idx}] {agent}")

        while True:
            print(f"\n--- Schritt {len(steps) + 1} ---")
            agent_idx = input(f"Wähle Agent Index (0-{len(available_agents) - 1}) oder 'q' zum Beenden: ")
            if agent_idx.lower() == "q":
                break

            try:
                agent_name = available_agents[int(agent_idx)]
                dependencies = input("Abhängigkeiten (IDs kommagetrennt, z.B. step1,step2) [leer für keine]: ").strip()
                dep_list = [d.strip() for d in dependencies.split(",")] if dependencies else []

                step_id = f"step_{len(steps) + 1}"
                steps.append({"id": step_id, "agent": agent_name, "dependencies": dep_list})
                print(f"✅ Schritt hinzugefügt: {step_id} ({agent_name})")
            except (ValueError, IndexError):
                print("❌ Ungültiger Index.")

        if not steps:
            print("Abbruch: Keine Schritte definiert.")
            return

        workflow_data = {"id": wf_id, "name": name, "description": description, "steps": steps}
        validation = validate_workflow(workflow_data, available_agents=set(available_agents))
        if not validation.ok:
            print("❌ Workflow validation failed:")
            for err in validation.errors:
                print(f" - {err}")
            return

        file_path = self.workflow_dir / f"{wf_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(validation.normalized, f, indent=4)

        print(f"\n🎉 Workflow erfolgreich erstellt: {file_path}")
        print(f"Starten mit: python src/agent_orchestrator.py --workflow {wf_id}")


if __name__ == "__main__":
    wizard = WorkflowWizard()
    wizard.run()
