# examples/board/ - a filled board
<!-- file-class: DOCTRINE -->

`board.json` is invented from start to finish: a fictional cafe, with every
field the page reads. JSON cannot carry a file-class comment, so treat it as part
of this DOCTRINE bundle.

To see it as a page, from the repository root:

```
python3 scripts/board/render.py --data examples/board/board.json --out /tmp/board.html
```

Then open `/tmp/board.html` in a browser. To start your own, copy `board.json` to
`registers/BOARD.json`, empty the lists, and have a session fill it at its next
open. `ops/BOARD.md` is the protocol.
