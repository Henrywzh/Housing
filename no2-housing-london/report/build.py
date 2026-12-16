"""Build the report from results/results.json, so every number in it comes from a notebook run.

    python report/build.py          # writes report/report.md + .pdf and report/summary.md + .pdf

`summary.src.md` is the two-page research summary built the same way.

`report.src.md` holds the text; a placeholder `{{section.key.subkey:fmt}}` is replaced by that value from the
results file, formatted with Python's format spec (e.g. `.1f`, `.0%`, `,.0f`, `+.2f`). A placeholder with no
value stops the build, so a number can never silently come from an older run.
"""
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE.parent / "results" / "results.json"
PAT = re.compile(r"\{\{\s*([A-Za-z0-9_.£,·<=≤ ()+\-]+?)\s*(?::([^}]*))?\}\}")


def lookup(r, path):
    """Dotted lookup; keys may themselves contain dots ("0.25"), so take the longest key that fits."""
    v, rest = r, path
    while rest:
        if not isinstance(v, dict):
            raise KeyError(path)
        fits = [k for k in v if rest == k or rest.startswith(k + ".")]
        if not fits:
            raise KeyError(path)
        k = max(fits, key=len)
        v, rest = v[k], rest[len(k) + 1:]
    return v


def render(src, r):
    missing = []

    def sub(m):
        try:
            v = lookup(r, m.group(1))
        except KeyError:
            missing.append(m.group(1))
            return m.group(0)
        if v is None:
            missing.append(m.group(1) + " (null)")
            return m.group(0)
        fmt = m.group(2) or ""
        out = format(v, fmt)
        return out.replace("-", "−") if isinstance(v, (int, float)) and out.startswith("-") else out

    text = PAT.sub(sub, src)
    left = re.findall(r"\{\{[^}]*\}\}", text)
    if missing or left:
        sys.exit("no value for: " + ", ".join(sorted(set(missing))) + (" | unparsed: " + ", ".join(left) if left else ""))
    return text


def main():
    r = json.loads(RESULTS.read_text())
    for name in ("report", "summary"):
        src = HERE / f"{name}.src.md"
        if not src.exists():
            continue
        (HERE / f"{name}.md").write_text(render(src.read_text(), r))
        subprocess.run(["pandoc", f"{name}.md", "-o", f"{name}.pdf", "--pdf-engine=xelatex", "--resource-path=."],
                       cwd=HERE, check=True)
        print(f"wrote {name}.md and {name}.pdf")


if __name__ == "__main__":
    main()
