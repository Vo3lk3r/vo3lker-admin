import logging
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any

import psutil

logger = logging.getLogger("ResourceMonitor")


@dataclass
class SystemResources:
    cpu_percent: float
    ram_percent: float
    available_ram_gb: float
    gpu_vram_percent: float | None = None
    gpu_name: str | None = None


class ResourceMonitor:
    """
    Überwacht Systemressourcen (CPU, RAM, VRAM) zur dynamischen Steuerung der Trainingslast.
    """

    def __init__(self, cpu_threshold: float = 85.0, ram_threshold: float = 90.0, vram_threshold: float = 85.0):
        self.cpu_threshold = cpu_threshold
        self.ram_threshold = ram_threshold
        self.vram_threshold = vram_threshold
        self.has_nvidia_gpu = shutil.which("nvidia-smi") is not None

    def get_gpu_info(self) -> dict[str, Any]:
        """Versucht GPU Informationen via nvidia-smi abzurufen."""
        if not self.has_nvidia_gpu:
            return {}

        try:
            # Abfrage von Auslastung und VRAM via nvidia-smi
            result = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu",
                    "--format=csv,nounits,noheader",
                ],
                capture_output=True,
                text=True,
                timeout=2,
            )
            if result.returncode == 0:
                lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                if not lines:
                    return {}
                parts = lines[0].split(",")
                if len(parts) >= 5:
                    name = parts[0].strip()
                    total = float(parts[1].strip())
                    used = float(parts[2].strip())
                    if total <= 0:
                        return {}
                    vram_percent = (used / total) * 100
                    return {"name": name, "vram_percent": vram_percent, "vram_used_mb": used, "vram_total_mb": total}
        except Exception:
            pass
        return {}

    def get_current_load(self) -> SystemResources:
        """Liest aktuelle Systemmetriken aus."""
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        gpu_info = self.get_gpu_info()

        return SystemResources(
            cpu_percent=cpu,
            ram_percent=mem.percent,
            available_ram_gb=mem.available / (1024**3),
            gpu_vram_percent=gpu_info.get("vram_percent"),
            gpu_name=gpu_info.get("name"),
        )

    def calculate_optimal_workers(self, current_workers: int, min_workers: int = 1, max_workers: int = 12) -> int:
        """
        Berechnet die optimale Anzahl paralleler Worker basierend auf der aktuellen Last.

        Logik:
        - Wenn CPU, RAM oder VRAM > Threshold: Reduziere Worker
        - Wenn Ressourcen < Threshold - Puffer: Erhöhe Worker
        """
        resources = self.get_current_load()
        min_workers = max(1, int(min_workers))
        max_workers = max(min_workers, int(max_workers))
        current_workers = max(min_workers, min(max_workers, int(current_workers)))
        new_workers = current_workers

        # Check thresholds
        overloaded = (
            resources.cpu_percent > self.cpu_threshold
            or resources.ram_percent > self.ram_threshold
            or (resources.gpu_vram_percent is not None and resources.gpu_vram_percent > self.vram_threshold)
        )

        if overloaded:
            reason = []
            if resources.cpu_percent > self.cpu_threshold:
                reason.append(f"CPU: {resources.cpu_percent}%")
            if resources.ram_percent > self.ram_threshold:
                reason.append(f"RAM: {resources.ram_percent}%")
            if resources.gpu_vram_percent is not None and resources.gpu_vram_percent > self.vram_threshold:
                reason.append(f"VRAM: {resources.gpu_vram_percent:.1f}%")

            logger.warning(f"Hohe Systemlast ({', '.join(reason)}). Drossle Training...")
            new_workers = max(min_workers, current_workers - 1)

        # Kapazität frei? (Alle Ressourcen müssen im grünen Bereich sein)
        else:
            can_increase = resources.cpu_percent < (self.cpu_threshold - 20) and resources.ram_percent < (
                self.ram_threshold - 15
            )
            # Falls GPU vorhanden, muss auch VRAM frei sein
            if resources.gpu_vram_percent is not None:
                can_increase = can_increase and (resources.gpu_vram_percent < (self.vram_threshold - 20))

            if can_increase and current_workers < max_workers:
                logger.info(
                    f"Systemkapazität verfügbar (CPU: {resources.cpu_percent}%, RAM: {resources.ram_percent}%). Erhöhe Last..."
                )
                new_workers = min(max_workers, current_workers + 1)

        return new_workers
