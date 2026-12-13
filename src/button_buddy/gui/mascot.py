"""Load the eight poses once with Tk, without an extra imaging dependency."""
from tkinter import PhotoImage

from .. import ROOT

POSES = ("setup", "settings", "inspect", "sleep", "coffee", "ready", "family", "play")


def portraits(root):
    sheet = PhotoImage(master=root, file=str(ROOT / "assets/mascot/dad.png"))
    portraits = {}
    for index, name in enumerate(POSES):
        y, x = divmod(index, 4)
        tile = PhotoImage(master=root)
        tile.tk.call(str(tile), "copy", str(sheet), "-from", x * sheet.width() // 4,
                     y * sheet.height() // 2, (x + 1) * sheet.width() // 4,
                     (y + 1) * sheet.height() // 2, "-subsample", 6, 6)
        portraits[name] = tile
    return portraits
