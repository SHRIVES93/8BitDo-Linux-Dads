"""Create a context note or validate one commit at a time."""
import argparse
import re
import subprocess
from pathlib import Path

prefix = "docs/commits/"
slug = r"[a-z0-9]+(?:-[a-z0-9]+)*"
subject = rf"(feat|fix|docs|test|refactor|perf|build|ci|chore|style|revert)(\({slug}\))?!?: \S.*"
fields = ["Problem", "Decision", "Affected paths", "Constraints", "Verification"]


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8", "replace")


def check(rev):
    message = git("show", "-s", "--format=%B", rev).strip()
    title, _, body = message.partition("\n\n")
    if not re.fullmatch(subject, title):
        raise SystemExit(f"{rev}: expected type(scope): summary")
    if not body.strip():
        raise SystemExit(f"{rev}: explain why and who benefits in the body")
    paths = git("diff-tree", "--root", "--no-commit-id", "-r", "--no-renames",
                "--diff-filter=A", "--name-only", "-z", rev).split("\0")
    notes = [p for p in paths if p.startswith(prefix) and p.endswith(".md")]
    if len(notes) != 1 or not re.fullmatch(prefix + slug + r"\.md", notes[0]):
        raise SystemExit(f"{rev}: add one new docs/commits/<slug>.md")
    note = git("show", f"{rev}:{notes[0]}")
    for field in fields:
        parts = re.findall(rf"^## {field}\n(.*?)(?=^## |\Z)", note, re.M | re.S)
        if len(parts) != 1 or parts[0].strip() in ("", "TODO"):
            raise SystemExit(f"{rev}: complete {field} in {notes[0]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["new", "check"])
    parser.add_argument("value", help="short slug or Git revision range")
    args = parser.parse_args()
    if args.action == "new":
        if not re.fullmatch(slug, args.value):
            parser.error("use lowercase words separated by hyphens")
        path = Path(prefix, args.value + ".md")
        with path.open("x", encoding="utf-8") as out:
            print("# " + args.value.replace("-", " ").capitalize(), file=out)
            for field in fields:
                print(f"\n## {field}\n\nTODO", file=out)
        print(path)
    else:
        for rev in git("rev-list", "--reverse", "--no-merges", args.value).splitlines():
            check(rev)
            print("OK", rev)


if __name__ == "__main__":
    main()
