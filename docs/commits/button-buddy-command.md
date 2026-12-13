# Introduce the Button Buddy command

## Problem

A fresh install exposed only the former product name in the terminal. Existing launchers and scripts already use that name.

## Decision

Add button-buddy as a relative symlink and register the new AppStream ID against the current desktop file. Show the invoked command in help and version output.

## Affected paths

bin/button-buddy, CLI, desktop metadata, Makefile, RPM recipe, install and removal scripts, README and staging tests.

## Constraints

Keep one program, launcher, user service and settings path. Refuse to replace an unrelated home command.

## Verification

Both scripts passed bash -n. The staging test verified both entry points, identical configuration, and a launchable desktop file.
