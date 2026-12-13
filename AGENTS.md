# Working on Button Buddy ’95

Read CONTRIBUTING.md before committing. For context on a path, run
`git log --oneline -- <path>`, then `git show --stat <sha>`. Read the
corresponding note with `git show <sha>:docs/commits/<slug>.md`.
Check current code before relying on historical decisions.

For each independently reversible change, create one note with
`python3 tools/change.py new <slug>`. Fill every section using the actual diff
and test results. Keep the note in the same commit. Write the subject and
body for the next human maintainer. Run the range check before handoff.

For the first 28 commits, read docs/history/<first-seven-SHA-characters>.md.
These summaries infer intent from history and list the original changed paths.
