# Browser server dependency

The unmodified [Waitress 3.0.2 wheel](https://pypi.org/project/waitress/3.0.2/)
is distributed under the included Zope Public License 2.1. Its SHA-256 is
pinned in `requirements-web.txt`; the application and installer verify it.
All installation formats carry the same wheel. Neither installation nor
launch runs pip or downloads Python packages.

To update it, review the upstream release notes and wheel checksum, then run:

```sh
python3 tools/update_web_dependency.py 3.0.2 --sha256 c56d67fd6e87c2ee598b76abdd4e96cfad1f24cacdea5078d382b1f9d7b5ed2e
```

The maintainer command uses pip's hash verification, refreshes the requirement,
wheel and license together, and removes the previous bundled wheel. Commit
those files with their context note after the launcher/server and supported
Python matrix pass. Do not unpack, patch or replace the wheel during install.
