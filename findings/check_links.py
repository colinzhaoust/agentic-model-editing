"""Check every link and image path in FINDINGS.md and in the appendix documents of findings/.

Usage, from the repository root:  python3 findings/check_links.py
Standard library only. Checks: relative file targets exist; #anchors exist in the target file (as id="..." or
as a heading); every appendix document is listed in the post's appendix and links back to the post.
Exit status 1 on any problem.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "FINDINGS.md"] + sorted((ROOT / "findings").glob("*.md"))
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
IMG = re.compile(r"<img[^>]*\ssrc=\"([^\"]+)\"")


def anchors(path):
    """Anchor names a Markdown renderer would give this file: explicit ids and heading slugs."""
    text = path.read_text(encoding="utf-8")
    ids = set(re.findall(r"id=\"([^\"]+)\"", text))
    for heading in re.findall(r"^#+\s+(.*)$", text, flags=re.M):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).strip().replace(" ", "-")
        ids.add(slug)
    return ids


def check(path):
    problems, count = [], 0
    text = path.read_text(encoding="utf-8")
    for target in LINK.findall(text) + IMG.findall(text):
        if re.match(r"^(https?:|mailto:)", target):
            continue
        count += 1
        file_part, _, anchor = target.partition("#")
        dest = (path.parent / file_part).resolve() if file_part else path
        if not dest.exists():
            problems.append(f"{path.relative_to(ROOT)}: missing file {target}")
            continue
        if anchor and dest.suffix == ".md" and anchor not in anchors(dest):
            problems.append(f"{path.relative_to(ROOT)}: missing anchor {target}")
    return problems, count


def main():
    problems, total = [], 0
    for path in FILES:
        found, count = check(path)
        problems += found
        total += count
    post = (ROOT / "FINDINGS.md").read_text(encoding="utf-8")
    for doc in sorted((ROOT / "findings").glob("A*.md")):
        if f"findings/{doc.name}" not in post.split("## Appendix")[-1]:
            problems.append(f"FINDINGS.md: appendix does not list {doc.name}")
        if "../FINDINGS.md#" not in doc.read_text(encoding="utf-8"):
            problems.append(f"{doc.name}: no link back to a section of the post")
    print(f"{len(FILES)} files, {total} local links and image paths checked, {len(problems)} problems")
    for line in problems:
        print("  " + line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
