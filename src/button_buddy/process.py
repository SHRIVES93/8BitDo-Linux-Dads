"""Short desktop queries with a bounded wait."""
import subprocess


def capture(*argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=8)
    return result.stdout.strip() if not result.returncode else ""
