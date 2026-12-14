"""Install the committed browser bundle without a Node.js runtime or build step."""
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from button_buddy.web_dependency import wheel_path


REQUIRED = ("index.html", "assets/app.js", "assets/app.css", "THIRD_PARTY_LICENSES.txt")


def install(destination):
    wheel = wheel_path(Path.cwd())
    source = Path("web/dist")
    files = []
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Missing browser bundle. Use an intact release or build web/dist first.")
    for item in sorted(source.rglob("*")):
        if item.is_symlink() or not (item.is_file() or item.is_dir()):
            raise ValueError("Unexpected file in the browser bundle. Use an intact release.")
        if item.is_file():
            files.append(item)
    if any(not (source / name).is_file() or not (source / name).stat().st_size for name in REQUIRED):
        raise ValueError("Incomplete browser bundle. Use an intact release or build web/dist first.")
    target = Path(destination) / source
    for item in files:
        output = target / item.relative_to(source)
        output.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        shutil.copyfile(item, output)
        output.chmod(0o644)
    for item in (Path("requirements-web.txt"), wheel.relative_to(Path.cwd()),
                 Path("vendor/python/WAITRESS-LICENSE.txt"), Path("vendor/python/README.md")):
        output = Path(destination) / item
        output.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        shutil.copyfile(item, output)
        output.chmod(0o644)


if __name__ == "__main__":
    try:
        install(sys.argv[1])
    except (IndexError, OSError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
