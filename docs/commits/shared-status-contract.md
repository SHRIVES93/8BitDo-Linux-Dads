# Generate companion status types from one schema

## Problem

The Python status payload, TypeScript interface and handwritten runtime parser
could drift independently as the service/browser boundary evolves.

## Decision

Define API 1 status fields in one JSON Schema subset and generate the client type
and shape validator. Keep recovery-state semantics in the client and mutation
validation in the core. CI checks generated-file drift, a real assembled backend
status, and shared legacy/recovery fixtures in both languages.

## Affected paths

`protocol/status-v1.schema.json`, compatibility fixtures, `tools/protocol_contract.py`,
the generated Decky module, protocol parser, tests and companion API documentation.

## Constraints

No runtime code generator or additional package dependency. Unknown schema keywords
fail generation. Additive response fields remain tolerated. Synthetic fixtures are
protocol evidence only and make no hardware support claims.

## Verification

Four generator/schema tests, 28 API tests and 14 TypeScript client tests passed.
`npm run typecheck` passed. Generated output matches the checked-in schema.
The older healthy API 1 and unreadable-settings recovery shapes remain readable.
