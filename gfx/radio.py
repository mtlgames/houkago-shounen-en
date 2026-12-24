"""Radio-cassette screen: key help and the handwritten song titles on five tapes."""
ROWS = ["radio_key_help", "tape_labels"]
UNCHANGED = ()

WHITE = (248, 248, 248)

# texture: (old lettering to remove, clean label on both sides of it; title as the script has it)
TAPES = {
    "tape1b": ((27, 51, 76, 7), "Romance"),
    "tape2b": ((26, 15, 77, 7), "Oyoge! Taiyaki-kun"),
    "tape3b": ((25, 50, 76, 8), "Toshishita no Otokonoko"),
    "tape4b": ((23, 50, 80, 8), "Beautiful Sunday"),
    "tape5b": ((26, 15, 76, 7), "Momen no Handkerchief"),
}


def draw(arc):
    a = arc("radio")
    # an original bar has a key icon every 48 columns
    for c, words in [(0, ["Select", "Play", "Back"]), (1, ["Select", "Stop", "Pause"]),
                     (8, ["Select", "Play", "Stop", "Pause"]), (9, ["Select", "Play", "Stop"])]:
        p = a.cell(5, c)
        p.bar([(3 + 48 * n, 12 + 48 * n, word) for n, word in enumerate(words)], p.near(WHITE))

    for name, (rect, title) in TAPES.items():
        t = arc("radio_mdl").tex(name)
        t.inpaint(rect, axis="x")
        x, y, w, _ = rect
        # this font's capitals start 6 rows under the line's top at size 10
        t.text((x + w // 2, y - 6), title, "PatrickHand-Regular.ttf", t.near((16, 8, 8)), size=10, anchor="m",
               width=w + 2, aa=True)
