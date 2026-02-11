import json
import math
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger(__name__)


class LoRATrainer:
    """
    Orchestrates LoRA (Low-Rank Adaptation) fine-tuning for specialized agents.
    Automatically extracts high-quality training data from system audit logs.
    """

    def __init__(self):
        self.root_dir = Path(__file__).parent.parent.parent
        self.audit_file = self.root_dir / "registers" / "audit_log.csv"
        self.training_data_dir = self.root_dir / "logs" / "training_data"
        self.training_data_dir.mkdir(parents=True, exist_ok=True)

    def extract_training_data(self, agent_type: str) -> str:
        """
        Scans audit logs for successful runs of a specific agent and exports them as JSONL.
        """
        agent_type = str(agent_type or "").strip()
        if not agent_type:
            logger.error("invalid_agent_type")
            return ""
        if not self.audit_file.exists():
            logger.error("audit_log_missing")
            return ""

        try:
            df = pd.read_csv(self.audit_file)
            required = {"result", "agent"}
            if not required.issubset(set(df.columns)):
                logger.error("audit_log_missing_columns", required=sorted(required))
                return ""
            # Filter for SUCCESS and the specific agent
            result_col = df["result"].astype(str).str.upper()
            agent_col = df["agent"].astype(str)
            success_data = df[(result_col == "SUCCESS") & (agent_col == agent_type)]

            if success_data.empty:
                logger.info("no_training_data_found", agent=agent_type)
                return ""

            output_file = self.training_data_dir / f"{agent_type}_lora_dataset.jsonl"

            # Simplified format for LoRA fine-tuning (Instruction, Input, Output)
            dataset = []

            def _clean_text(value: object) -> str:
                if value is None:
                    return ""
                if isinstance(value, float) and math.isnan(value):
                    return ""
                text = str(value)
                return "" if text.strip().lower() in {"nan", "none"} else text

            for _, row in success_data.iterrows():
                input_data = _clean_text(row.get("input_data", ""))
                output_data = _clean_text(row.get("output_data", ""))
                if not input_data.strip() and not output_data.strip():
                    continue
                dataset.append(
                    {
                        "instruction": f"Perform task as a {agent_type}",
                        "input": input_data,
                        "output": output_data,
                    }
                )
            if not dataset:
                logger.info("no_usable_training_data_found", agent=agent_type)
                return ""

            with open(output_file, "w", encoding="utf-8") as f:
                for entry in dataset:
                    f.write(json.dumps(entry) + "\n")

            logger.info("training_data_exported", agent=agent_type, count=len(dataset))
            return str(output_file)
        except Exception as e:
            logger.error("extraction_failed", error=str(e))
            return ""

    async def trigger_lora_training(self, dataset_path: str, base_model: str = "llama-3-8b"):
        """
        Triggers the actual fine-tuning process (Simulated for current environment).
        In a GPU-ready environment, this would call PEFT/AutoTrain.
        """
        if not dataset_path:
            return

        logger.info("lora_training_initiated", model=base_model, dataset=dataset_path)
        # Simulation of training process
        # 1. Load Base Model with 4-bit quantization (bitsandbytes)
        # 2. Apply LoRA Config (r=8, alpha=32)
        # 3. Train using SFTTrainer
        # 4. Save Adapter
        logger.info("lora_training_completed", adapter_path=f"models/adapters/{base_model}_specialized")


# Global instance
lora_manager = LoRATrainer()
