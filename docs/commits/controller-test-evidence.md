# Controller test evidence

## Problem

People with a controller the maintainer cannot test need to know how to
contribute. The report already collected trial results, but the README and
PR template left the evidence needed for a controller change unclear.

## Decision

Invite reports and fixes for hardware beyond the maintainer’s collection.
Ask for reproducible steps and a trial table or reviewed report tied to
the tested build. Put controller results before the optional whole-build
table. Ask for before and after observations on fixes. Keep guide requests
available to people who need help getting to their first test.

## Affected paths

- `README.md` describes the maintainer’s testing plans and links the two routes.
- `CONTRIBUTING.md` describes the evidence for a bug, fix or new controller.
- `.github/ISSUE_TEMPLATE/controller-report.md` prompts for observed results.
- `.github/PULL_REQUEST_TEMPLATE.md` asks for the checks and supporting report.

## Constraints

Keep incomplete and failed trials useful. Remove identifying details before
sharing. Preserve the guide generator’s model and connection fields.
Community results apply per feature and setup. Only the maintainer’s own
tests can earn Pudgy Approved. No change to badges, report formats or runtime.

## Verification

- `python3 -B -m unittest discover -s tests -p test_controller_guide.py` passed
  all 12 tests, including guide generation from the report template.
- Three documentation tests passed for current instructions, link parsing
  and section IDs. In a partial checkout, checked 590 destinations in 48
  active pages against the Git tree and Markdown headings, and parsed the
  issue template front matter as YAML.
- `git diff --check` passed. No hardware tests or live issue submissions.
