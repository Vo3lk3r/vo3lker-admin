import pathlib

m = {
    "-": "-",
    "-": "-",
    "->": "->",
    "<-": "<-",
    "'": "'",
    "'": "'",
    """:'"',""": '"',
    "...": "...",
    "\u00a0": " ",
    "\u202f": " ",
    "\u2009": " ",
    "\u200a": " ",
}
changed = []
for p in pathlib.Path(".").rglob("*"):
    if p.is_file() and ".git" not in p.as_posix():
        try:
            s = p.read_text(encoding="utf-8")
        except:
            continue
        s2 = s
        for k, v in m.items():
            s2 = s2.replace(k, v)
        if s2 != s:
            p.write_text(s2, encoding="utf-8")
            changed.append(str(p))
print("\n".join(changed))
