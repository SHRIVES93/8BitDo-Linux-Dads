# Reviewed CI dependencies

## Problem

External Actions used mutable major-version tags with no checked-in update
cadence. The declared Python 3.9 minimum and a current interpreter were not
explicit test gates, allowing runner-default changes to conceal compatibility
regressions.

## Decision

Pin external Actions to upstream-verified full commit revisions and retain
readable major-version comments. Add weekly reviewed Dependabot proposals for
Actions and locked Decky npm dependencies. Keep normal context-note/PR gates and
no automerge exception. Add a Python 3.9/3.15 suite with a real virtual Tk display
and packaging tests; make the existing required bundle depend on both legs.

## Affected paths

.github/workflows/*.yml, .github/dependabot.yml, CONTRIBUTING.md,
packaging/README.md and this note.

## Constraints

Do not broaden runtime dependencies, change the declared floor or imply
end-of-life interpreters are security-supported. Bot proposals must be converted
into reviewed atomic context-note commits. Native distribution integration stays
in its own jobs; this matrix is not a physical compatibility claim.

## Verification

Read upstream Actions Git refs and pinned their commit objects. Confirmed
Python.org's current 3.15 series and actions/python-versions Ubuntu 24.04 x64
manifest entries for 3.15.3 and 3.9.25. Parsed all workflow/Dependabot YAML and
reviewed that bundle fails on matrix failure/skip. The local environment only
has Python 3.12 and no Xvfb, so the two new interpreter legs require hosted CI;
no local execution of those legs is claimed.
