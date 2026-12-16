# Controller identification photos

Each model has a photo in the offline controller picker. The images come
from [8BitDo](https://support.8bitdo.com/), Nintendo, Microsoft and PlayStation.
Choose **Another controller / I’m not sure** if your model is missing.

The picker groups colors and limited editions under one card per hardware
model. It is not a complete sales inventory. Most photos show an example
finish. The [Ultimate 3-mode](https://www.8bitdo.com/ultimate-3-mode-controller-xbox/)
also has a [Rare edition](https://www.8bitdo.com/ultimate-3-mode-controller-rare-40th/)
photo. Choose the detected connection separately. A photo never supplies a
USB ID or permission to change a device.

Search for **NSO** to find Nintendo Switch Online models. Each entry links
to its manufacturer. An adapter pairing listed in the
[8BitDo firmware notes](https://support.8bitdo.com/) still needs a separate
PC wake test.

## Compare similar controllers

| Picker photo | What to look for |
| --- | --- |
| ![Left NES controller](nso-nes.png) | Both [NES controllers](https://www.nintendo.com/us/store/products/nintendo-entertainment-system-controllers/) use the same entry. The release arrows point in opposite directions. |
| ![Famicom Controller I](nso-famicom.png) | In the [Famicom pair](https://store-jp.nintendo.com/item/hardware-accessory/VM_HAC_A_LRKHV), Controller I has Start and Select. Controller II has a microphone grille. |
| ![Three-button Genesis](nso-genesis.png) | Choose **NSO SEGA Genesis (Mega Drive)** for the three-button Genesis or the [six-button Mega Drive](https://support.nintendo.com/jp/switch/controller/sega_megadrive.html). Check the layout in Steam. |
| ![Red Xbox One Bluetooth controller](xbox-one-bluetooth.png) | The faceplate surrounds the Xbox button on the Bluetooth model. See the [white model 1708 at iFixit](https://www.ifixit.com/Device/Xbox_One_Wireless_Controller_Model_1708). The [Series X and S controller](xbox-series.png) adds a Share button and a circular D-pad. |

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

Images are static RGB PNGs, 220 × 165 pixels. Save each model photo as
`<model-id>.png`. Preserve the aspect ratio and pad with white. Animated
source files contribute one documented frame. No runtime Pillow dependency
or remote image loading is required.

To replace a photo, use the official image for that exact model, review the
selected frame, keep the same dimensions, and update its source records and
hashes. Check similar names such as Ultimate 3-mode, Ultimate 3-mode Rare,
Ultimate 2 Wireless, Ultimate 2 Bluetooth and Pro 3 separately.

## Rights and attribution

Product photos, product designs and brand marks remain the property of
8BitDo, Nintendo, Microsoft, Sony Interactive Entertainment and their
respective rights holders. The repository's MIT license applies to its
original code. It does not grant a license to these third-party
images or trademarks. These thumbnails identify existing products and do not
imply endorsement, affiliation or a manufacturer support commitment.

The Rare edition includes Rare and Xbox marks. Other photos may show marks
belonging to SEGA or SNK. Retain this notice and the provenance
manifest when distributing the bundled catalog.
