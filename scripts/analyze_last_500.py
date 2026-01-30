import re
from datetime import datetime


def analyze_logs(file_path, limit=500):
    start_pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) \[INFO\s+\] --- Starte Trainings-Zyklus (\d+) ---"
    )
    end_pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) \[INFO\s+\] Zyklus (\d+) erfolgreich abgeschlossen."
    )

    cycles = {}
    completed_cycles = []

    with open(file_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            start_match = start_pattern.search(line)
            if start_match:
                ts_str, cycle_id = start_match.groups()
                ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S,%f")
                cycles[cycle_id] = {"start": ts}
                continue

            end_match = end_pattern.search(line)
            if end_match:
                ts_str, cycle_id = end_match.groups()
                ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S,%f")
                if cycle_id in cycles:
                    cycles[cycle_id]["end"] = ts
                    duration = (ts - cycles[cycle_id]["start"]).total_seconds()
                    completed_cycles.append({"id": cycle_id, "duration": duration, "timestamp": ts})

    # Sort by timestamp and take the last 'limit'
    completed_cycles.sort(key=lambda x: x["timestamp"])
    last_500 = completed_cycles[-limit:] if len(completed_cycles) >= limit else completed_cycles

    if not last_500:
        print("Keine abgeschlossenen Zyklen gefunden.")
        return

    durations = [c["duration"] for c in last_500]
    avg_duration = sum(durations) / len(durations)
    max_duration = max(durations)
    min_duration = min(durations)

    # Error analysis
    error_count = 0
    warning_count = 0
    with open(file_path, encoding="utf-8", errors="ignore") as f:
        # We only want to check the range of the last 500 cycles
        # This is a bit tricky, but we can check the time range
        start_time = last_500[0]["timestamp"]
        end_time = last_500[-1]["timestamp"]

        f.seek(0)
        for line in f:
            # Simple timestamp extraction
            ts_match = re.search(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3})", line)
            if ts_match:
                ts = datetime.strptime(ts_match.group(1), "%Y-%m-%d %H:%M:%S,%f")
                if start_time <= ts <= end_time:
                    if "[ERROR   ]" in line:
                        error_count += 1
                    if "[WARNING ]" in line:
                        warning_count += 1

    print(f"Analyse der letzten {len(last_500)} Trainingseinheiten:")
    print(f"- Zeitspanne: {start_time} bis {end_time}")
    print(f"- Durchschnittliche Dauer: {avg_duration:.2f}s")
    print(f"- Maximale Dauer: {max_duration:.2f}s")
    print(f"- Minimale Dauer: {min_duration:.2f}s")
    print(f"- Fehler (ERROR) im Zeitraum: {error_count}")
    print(f"- Warnungen (WARNING) im Zeitraum: {warning_count}")


if __name__ == "__main__":
    analyze_logs("logs/training.log")
