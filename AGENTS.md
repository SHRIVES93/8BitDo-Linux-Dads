# Working on PudgyPad

Read CONTRIBUTING.md before committing. For context on a path, run
`git log --oneline -- <path>`, then `git show --stat <sha>`. Read the
corresponding note with `git show <sha>:docs/commits/<slug>.md`.
Check current code before relying on historical decisions.

Before changing docs or user-visible behavior, follow the
[writing rules and ownership map](docs/development/README.md#documentation-owners).
Write for a first install. When behavior changes, replace obsolete instructions
throughout the active docs. Keep the previous workflow in Git history.
For capability questions, start with the [event map](docs/architecture/README.md#events-and-actions).
Trace the action to its implementation and tests at the relevant tag or commit.
Cite the paths and symbols you checked. Identify what still needs a hardware test.

Create infographics only for user-facing documentation updates where a visual
meaningfully improves understanding, or for fully tested features after the
exact release has been accepted and promoted to the stable channel. See
`docs/development/release-infographics.md`. Reuse accurate existing artwork;
default to one consolidated card per eligible stable feature release. Do not
generate images for individual commits, PRs, previews, nightlies, roadmap
items, routine fixes, refactors or version bumps. Do not stage speculative
stable art or generate images just to satisfy CI. Record hardware limits
accurately and keep captions and alt text with new graphics.

For each independently reversible change, create one note with
`python3 tools/change.py new <slug>`. Fill every section using the actual diff
and test results. Keep the note in the same commit. Write the subject and
body for the next human maintainer. Run the range check before handoff.

For the first 34 commits, read docs/history/<first-seven-SHA-characters>.md.
These summaries infer intent from history and list the original changed paths.
