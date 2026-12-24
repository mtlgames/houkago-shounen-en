"""Popup buttons and the key-help bars (popup and its twin in mini_mapSP). The pilot: copy how this one is made."""
ROWS = ["popup_yesno", "key_help", "map_key_help"]
UNCHANGED = ()

WHITE = 12  # ink of the bars

SELECT, A, B = (3, 12), (51, 60), (99, 108)  # columns of the key icons in the original bars


def draw(arc):
    p = arc("popup")
    for c, word in enumerate(["Yes", "Yes", "No", "No"]):
        b = p.cell(9, c)
        lit = c % 2  # the pressed button: dark letters on cream
        b.fill((10, 2, 36, 12), 11 if lit else 2)
        b.text((28 + lit, 2), word, "helvb", 1 if lit else WHITE, anchor="m")

    for a, m in ((p, 13), (arc("mini_mapSP"), 6)):
        for c in (1, 2, 4, 5):
            parts = [(0, 25, "Zoom out" if c in (1, 4) else "Zoom in"), (60, 83, "Save"), (129, 138, "Menu")]
            a.cell(m, c).bar(parts + [(193, 202, "Help")] * (c > 2), WHITE)
        a.cell(m, 3).bar([(3, 12, "Close menu")], WHITE)

    help_bars = {
        1: [(*SELECT, "Select"), (*A, "OK"), (*B, "Back")],
        2: [(*SELECT, "Select"), (*A, "Enter"), (126, 135, "Delete / Back")],
        3: [(*SELECT, "Select"), (*A, "Enter"), (126, 135, "Back")],
        4: [(*SELECT, "Select"), (*A, "OK"), (*B, "Close")],
        5: [(*SELECT, "Select"), (*A, "Back")],
        6: [(*SELECT, "Select"), (*A, "View photo"), (129, 138, "Back")],
        7: [(*SELECT, "Select"), (*A, "Look inside"), (119, 128, "Back")],
        8: [(*SELECT, "Select"), (*A, "Back"), (98, 121, "Help")],
        9: [(*SELECT, "Select"), (*A, "Read notes"), (128, 137, "Back")],
        10: [(3, 12, "Back"), (51, 60, "Change name")],
        11: [(*SELECT, "Select"), (*A, "OK"), (*B, "Cancel")],
        13: [(*SELECT, "Select"), (*A, "OK"), (98, 121, "Help")],
        14: [(*SELECT, "Select"), (*A, "OK"), (*B, "Back")],
        15: [(3, 12, "Back")],
    }
    for c, parts in help_bars.items():
        p.cell(17, c).bar(parts, WHITE)
