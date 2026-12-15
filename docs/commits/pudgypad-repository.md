# PudgyPad repository

## Problem

A repository rename would prevent release jobs from running and leave installer links pointing to the former address.

## Decision

Bind publishing and attestation jobs to the existing numeric repository ID. Use SHRIVES93/pudgypad for channel verification, package metadata and current links.

## Affected paths

GitHub workflows and templates, tools/publish_channels.py, baseline downloader, package descriptors, desktop, plugin, browser fixtures and active documentation.

## Constraints

Keep the same owner, repository identity, event checks, release filenames and historical records. Do not publish a release.

## Verification

All 31 release channel tests and 26 web tests passed. Confirmed repository ID 1494636265 through GitHub. No hardware or live publishing tested.
