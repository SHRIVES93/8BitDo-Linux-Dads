# Controller identification photos

These small product photos help users recognize a controller during setup.
They are downloaded from the official [8BitDo support catalog](https://support.8bitdo.com/)
and bundled so the selector works without a network connection. They are
manufacturer photos, not generated illustrations.

The picker groups colors and limited editions under one card per hardware
model. It is not a complete sales inventory. Most photos show an example
finish. The [Ultimate 3-mode](https://www.8bitdo.com/ultimate-3-mode-controller-xbox/)
also has a [Rare edition](https://www.8bitdo.com/ultimate-3-mode-controller-rare-40th/)
photo. Choose the detected connection separately. A photo never supplies a
USB ID or permission to change a device.

Search for **NSO** to find Nintendo Switch Online models. Nintendo, Xbox
and PlayStation controllers without a sourced photo use a generic icon.
Each entry links to its manufacturer. An adapter pairing listed in the
[8BitDo firmware notes](https://support.8bitdo.com/) still needs a separate
PC wake test.

## Register a colorway

Use the [offline catalog](../../src/button_buddy/controller_catalog.py).
Compare the exact model in the [8BitDo store](https://shop.8bitdo.com/) and
the manufacturer page linked from its catalog record. Add a stable key to
`_FINISHES` and an edition label in `_EDITION_NAMES` if needed. For example,
the [Pro 3](https://shop.8bitdo.com/products/8bitdo-pro-3) and its
[Tomb Raider edition](https://www.8bitdo.com/pro3-tr30th/) use one model.
Keep distinct wired, receiver and Bluetooth hardware separate. A new model
starts unverified. Add it to `_VERIFIED` only with a [documented setup](../../docs/hardware-notes.md).

## Sources and preparation

[manifest.json](manifest.json) records every original image URL, source page,
retrieval date, original file SHA-256, selected frame, original dimensions,
output SHA-256 and output dimensions. The corresponding model entry links
to an official product page or FAQ. See the [hands-on results](../../docs/pudgy-approved.md)
for Linux input, PC wake and TV recovery.

Images are static RGB PNGs, 220 × 165 pixels. They preserve the aspect ratio
of a reviewed product photo, with white padding where necessary. Animated
source files contribute one documented frame. No runtime Pillow dependency
or remote image loading is required.

To replace a photo, use the official image for that exact model, review the
selected frame, keep the same dimensions, and update its source records and
hashes. Check similar names such as Ultimate 3-mode, Ultimate 3-mode Rare,
Ultimate 2 Wireless, Ultimate 2 Bluetooth and Pro 3 separately.

## Rights and attribution

Product photos, product designs and brand marks remain the property of
8BitDo and their respective rights holders. The repository's MIT license
applies to its original code; it does not grant a license to these third-party
images or trademarks. These thumbnails identify existing products and do not
imply endorsement, affiliation or a manufacturer support commitment.

The Rare edition includes Rare and Xbox marks. Other photos may show marks
belonging to Microsoft, Nintendo or SNK. Retain this notice and the provenance
manifest when distributing the bundled catalog.
