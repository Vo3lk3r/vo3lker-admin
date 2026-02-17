from pathlib import Path

path = Path("docker-compose.yml")
text = path.read_text()
target = "\r\n    ports:\r\n      -  8501:8501\r\n"
if "      - 8502:8502\r\n" not in text:
    if target not in text:
        raise SystemExit("pattern missing")
    text = text.replace(target, "\r\n    ports:\r\n      - 8501:8501\r\n      - 8502:8502\r\n", 1)
path.write_text(text)
