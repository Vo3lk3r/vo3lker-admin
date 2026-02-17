from __future__ import annotations

from types import SimpleNamespace

from src.utils.resource_monitor import ResourceMonitor, SystemResources


def test_get_gpu_info_returns_empty_when_no_gpu():
    monitor = ResourceMonitor()
    monitor.has_nvidia_gpu = False
    assert monitor.get_gpu_info() == {}


def test_get_gpu_info_parses_nvidia_output(monkeypatch):
    monitor = ResourceMonitor()
    monitor.has_nvidia_gpu = True

    fake_result = SimpleNamespace(
        returncode=0,
        stdout="NVIDIA RTX 4090, 24564, 12282, 12282, 55\n",
    )
    monkeypatch.setattr("src.utils.resource_monitor.subprocess.run", lambda *a, **k: fake_result)

    info = monitor.get_gpu_info()
    assert info["name"] == "NVIDIA RTX 4090"
    assert round(info["vram_percent"], 1) == 50.0
    assert info["vram_total_mb"] == 24564.0


def test_get_gpu_info_handles_zero_total(monkeypatch):
    monitor = ResourceMonitor()
    monitor.has_nvidia_gpu = True
    fake_result = SimpleNamespace(returncode=0, stdout="GPU, 0, 10, 0, 99\n")
    monkeypatch.setattr("src.utils.resource_monitor.subprocess.run", lambda *a, **k: fake_result)
    assert monitor.get_gpu_info() == {}


def test_calculate_optimal_workers_reduces_when_overloaded(monkeypatch):
    monitor = ResourceMonitor(cpu_threshold=85.0, ram_threshold=90.0, vram_threshold=85.0)
    monkeypatch.setattr(
        monitor,
        "get_current_load",
        lambda: SystemResources(cpu_percent=95.0, ram_percent=50.0, available_ram_gb=10.0, gpu_vram_percent=None),
    )
    out = monitor.calculate_optimal_workers(current_workers=3, min_workers=2, max_workers=6)
    assert out == 2


def test_calculate_optimal_workers_increases_when_capacity_free(monkeypatch):
    monitor = ResourceMonitor(cpu_threshold=85.0, ram_threshold=90.0, vram_threshold=85.0)
    monkeypatch.setattr(
        monitor,
        "get_current_load",
        lambda: SystemResources(cpu_percent=20.0, ram_percent=30.0, available_ram_gb=12.0, gpu_vram_percent=None),
    )
    out = monitor.calculate_optimal_workers(current_workers=3, min_workers=1, max_workers=4)
    assert out == 4


def test_calculate_optimal_workers_clamps_invalid_bounds(monkeypatch):
    monitor = ResourceMonitor(cpu_threshold=85.0, ram_threshold=90.0, vram_threshold=85.0)
    monkeypatch.setattr(
        monitor,
        "get_current_load",
        lambda: SystemResources(cpu_percent=95.0, ram_percent=95.0, available_ram_gb=1.0, gpu_vram_percent=95.0),
    )
    out = monitor.calculate_optimal_workers(current_workers=0, min_workers=0, max_workers=0)
    assert out == 1
