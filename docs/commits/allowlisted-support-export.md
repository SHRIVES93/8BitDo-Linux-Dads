# Allowlisted support export

## Problem

The selected support export copied entire stored observation/context objects except the local selection hash. The current writer used sanitized fields, but an additive future field or an edited history file could carry arbitrary private text into that export. Copying the entire doctor report had the same coupling to future diagnostics fields.

## Decision

Project local history and current diagnostics through a separate explicit export schema. Keep dated user answers, public numeric versions, fixed preference values, numeric display modes, selected USB status, relevant service/wake states and known motherboard catalog references. Check both field names and permitted values. Omit unknown fields, raw logs and guidance, arbitrary labels, raw DMI identity text, private comparison hashes and local record identifiers. Preserve the original history byte for byte. Continue creating only a new private file and never upload it.

## Affected paths

`verification.py` adds explicit public context, observation and diagnostic projections. `tests/test_verification.py` injects private text at known and unknown nested fields and verifies that export excludes it without editing history; it also checks useful public values, private file mode and refusal to overwrite a file. The setup reference describes the shareable subset.

## Constraints

Keep local history schema 1 and existing saved evidence. Field additions to history do not automatically become export fields. Only the selected USB ID and port enter the USB list. Physical observations remain user reports, and additional machine-specific details require deliberate review before sharing. No change to API status or hardware certification.

## Verification

`python3 -B -m unittest discover -s tests -p test_verification.py -v` passed all 14 persistence, live-context and export tests. `python3 -B -m unittest discover -s tests -p test_documentation.py` passed both reference tests. `git diff --check` passed. Tests use isolated files and diagnostic doubles; no real device data was exported, no upload occurred, and no physical hardware or desktop behavior was certified.
