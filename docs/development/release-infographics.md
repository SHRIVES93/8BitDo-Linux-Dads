# Release and feature infographics

Every newly available user-facing feature gets an infographic. Every new
release gets an overview using the same template, including previews and
bug-fix releases. This keeps announcements recognizable and gives players a
quick explanation of what changed and how to use it.

## Start with the master

- Template ID: `button-buddy-release-v1`
- Reference PNG: `assets/releases/templates/release-feature-v1.png`
- [View the master](https://github.com/SHRIVES93/8BitDo-Linux-Dads/blob/main/assets/releases/templates/release-feature-v1.png)
- [Manifest example](https://github.com/SHRIVES93/8BitDo-Linux-Dads/blob/main/assets/releases/templates/manifest.example.json)
- [Copy and caption template](https://github.com/SHRIVES93/8BitDo-Linux-Dads/blob/main/assets/releases/templates/copy.template.md)

These authoring assets live in the source repository. The PNG is a retained
visual reference for an image generator or designer, not a layered design
file. Preserve the master and create separate finished graphics. The
original artwork was AI-generated, consistent with the project's
[AI disclosure](../../README.md#ai-disclosure-and-a-note-from-a-tired-dad).

Keep the glasses-wearing pixel penguin, orange beak, white socks, lime-green
clogs, gray controller and neon pixel heart recognizable. Use a near-black
background, cream headline and lime/cyan accents. Change the penguin's pose
to explain the feature. Keep **Less tinkering. More gaming.** as the tagline.
Prefer a portrait 4:5 composition, short pixel-font headings and a readable
body font. Keep all information legible on a phone.

## Choose a card

| Section | Feature card | Release overview |
| --- | --- | --- |
| Headline | Feature name or player benefit | Release name or theme |
| Supporting line | What this makes easier | What improves in the update |
| Version and status | First released version and actual availability | Release version and preview/stable status |
| Penguin scene | Demonstrate the feature's purpose | Illustrate the release theme |
| Three-card row | How to use it: setup, action, result | Release highlights: up to three improvements |
| Before you play | Hardware, connection, setup, compatibility and limits | Upgrade steps, migration and compatibility changes |
| Footer | Update call to action | Update call to action |

Use fewer panels when appropriate. Do not invent an extra step to fill a
box. A larger release can use additional images; do not shrink all its
details into one unreadable graphic. Put longer instructions and clickable
release/guide links in the Markdown caption.

## Prepare the copy

Fill this brief from the exact release documentation or tested revision:

```text
Card type: feature / release
Version:
Release status: preview / stable / unreleased
Feature status: available / experimental / planned
Headline: 2–6 words
Benefit: one short sentence
Penguin scene:
Row heading: How to use it / Release highlights
Panel 1 title and detail:
Panel 2 title and detail:
Panel 3 title and detail:
You'll need:
Good to know:
Call to action:
Release URL:
Guide URL:
Verified source: release tag or commit and relevant documentation
Plain-text caption:
Alt text:
```

Keep release status and feature status separate in the brief. An available
feature in a preview should visibly say **Available in preview**. Show
**Experimental** when appropriate. A roadmap graphic must say **Planned**,
use **Read the roadmap**, and stay out of the released new-feature list.
Do not invent a version, delivery date or hardware-test result.

A pictured control is an instruction. Verify its label and highlight. Keep
controller connection, waking the PC, refreshing the display, switching the
TV input and opening Steam distinct. Earlier artwork can contain outdated
instructions; use it for style only. Claims about supported controller
families require evidence for that actual scope.

## Generate the infographic

Supply the master PNG as a reference image together with the completed
brief. Use the available image-generation capability, or have a designer
follow the same visual system. A reusable prompt is:

> Create a Button Buddy ’95 release or feature infographic using the retained
> template PNG as the layout and style reference. Preserve the recognizable
> penguin with glasses, white socks, lime-green clogs, gray controller, neon
> pixel heart, cream lettering, dark pixel background and lime/cyan accents.
> Change the penguin's activity to illustrate the supplied feature. Use the
> completed brief as the only source of feature facts. Keep the headline,
> short benefit, version, availability label, panel row, requirements strip,
> call to action and tagline in the same visual hierarchy. For a feature,
> use “How to use it”; for a release, use “Release highlights”. Remove unused
> panels and reflow the layout. Render the supplied final copy exactly and
> replace every placeholder. Highlight controls only when verified. Use a
> portrait 4:5 canvas, crisp pixel artwork, large readable text, generous
> margins and restrained neon decoration. Do not add claims, screenshots,
> compatibility badges or QR codes that are absent from the brief. Return
> one finished flat infographic, not a mockup.

Inspect the finished PNG for wording, version, status, control labels,
hardware details, clipping, readability and mascot consistency. Keep a
plain-text equivalent and useful alt text. A URL printed inside an image
is not clickable.

## Commit the release graphics

For a release `X.Y.Z`, use `assets/releases/vX.Y.Z/`:

| File | Purpose |
| --- | --- |
| `manifest.json` | Version, template, new-feature list and card references |
| `release.png` / `release.md` | Overview and its copy/caption |
| `<feature-slug>.png` / `<feature-slug>.md` | One card and caption per new feature |

Copy the example manifest and replace its example version, feature slug,
paths and descriptions. The manifest schema is:

```json
{
  "schema_version": 1,
  "template": "button-buddy-release-v1",
  "version": "X.Y.Z",
  "new_features": ["feature-slug"],
  "cards": [
    {
      "kind": "release",
      "image": "release.png",
      "copy": "release.md",
      "alt": "Describe the overview and its useful visual information."
    },
    {
      "kind": "feature",
      "feature": "feature-slug",
      "image": "feature-slug.png",
      "copy": "feature-slug.md",
      "alt": "Describe the feature, illustrated action and result."
    }
  ]
}
```

List every newly available user-facing feature in `new_features`, with one
matching feature card per slug and exactly one overview. A bug-fix-only
release uses `"new_features": []` and an overview. File paths are relative
to that version's directory; keep them local and unique. Record actual
status, sources, requirements and a usable caption in each Markdown file.
The JSON shown here contains placeholders and is not a finished manifest.

For preparatory work that does not make a feature available, explain the
scope in the PR and complete the graphics with its release. Documentation
and internal-only changes without a new release need no announcement.
Historical releases do not need retrospective graphics.

## Required release check

After committing the release assets, run:

```bash
python3 tools/release_infographics.py check origin/main..HEAD
```

The existing required **Commit context / check** job runs this command for
the proposed commit range. When a commit introduces a new `VERSION`, the
check requires that version's manifest and validates the committed assets
at the PR tip. It also validates existing version manifests. A release
overview and one card per declared new-feature slug must have unique PNG
and Markdown paths, meaningful copy and useful alt text. Paths must use
lowercase filenames inside the version directory. PNGs must be at least
256 pixels on each side, alt text must contain at least four words and
companion Markdown at least eight. These are minimum checks; reviewers
still judge readability and usefulness. An unchanged copy of the blank
master is rejected. Untracked local files do not satisfy the check.

This introduction does not require graphics for the existing version.
Changes without a version update do not trigger historical backfilling.
Contributors still need to complete feature cards when the feature becomes
available, even when an implementation is prepared across several PRs.
Bring older branches up to date with `main` so the master exists at the PR
head; the check does not borrow files from GitHub's temporary merge checkout.

The check confirms the declared template, files and feature-card coverage.
Reviewers verify that the actual design follows the master, the declared
new-feature list is complete, and all behavior and compatibility claims
match the release. The check cannot judge those visual or product facts.

## Publish with the update

1. Review the release overview, every new-feature card and all companion
   text against the tested revision. Confirm that the new-feature list is
   complete and planned capabilities are not presented as available.
2. Follow the [publishing guide](../publishing.md). Include the cards and
   their plain-text captions in release notes. Link the relevant user guide.
3. Pin image URLs to the release tag. For example, after publishing a tag,
   use the corresponding raw GitHub image URL rather than a `main` URL.
4. Reuse the same graphics for the feature's documentation and social
   announcement when those publications are part of the task.

Image generation and publishing are deliberate release steps. The
repository does not call a paid image API or publish announcements in the
background.
