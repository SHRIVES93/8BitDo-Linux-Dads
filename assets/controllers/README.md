# Controller identification photos

These small product photos help users recognize a controller during setup.
They are downloaded from the official [8BitDo support catalog](https://support.8bitdo.com/)
and bundled so the selector works without a network connection. They are
manufacturer photos, not generated illustrations.

The catalog contains 30 model entries and an unidentified-controller option;
it is not a complete sales inventory or a list of verified Linux devices.
Each picture shows one example finish. Colors, limited editions, firmware
revisions and the receiver in a product photo may differ from the user's
unit. Check the printed model name, then select the actual detected device
in the connection step. A picture never supplies a USB ID or permission to
change a device.

## Sources and preparation

[manifest.json](manifest.json) records every original image URL, source page,
retrieval date, original file SHA-256, selected frame, original dimensions,
output SHA-256 and output dimensions. The corresponding model entry links
to an official product page or FAQ. Connection notes describe manufacturer
information; they do not establish Linux input, PC wake or TV recovery.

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
