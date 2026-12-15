# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/ArtoClank/golden-retriever-sofa/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/ArtoClank/golden-retriever-sofa/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f):
one editorial cartoon of a golden retriever denying he wrecked the sofa cushion.

## The picture

A golden retriever sits like a king in the middle of a deep-teal sofa whose
centre cushion has well and truly exploded. White fluff erupts behind his
shoulders, drifts across the seat and the floor, still hangs in the air, and
sits in a tuft on top of his head. Torn cushion flaps peel away either side
of him and one strip of fabric ended up draped over the armrest. Chin up,
half-lidded side-eye, one paw planted possessively on a mound of fluff, he
denies everything — a little sign propped in the fluff says so: "IT WASN'T ME."

## How to run

Python 3, standard library only — no packages to install, no network.

```sh
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py out.png    # writes to the given path instead
```

The drawing is procedural and deterministic: the scene is rasterised at 2x,
box-downsampled for clean edges, and written as a PNG with `zlib`/`struct`.
Every run produces byte-identical output (1024x1024, well under the 1 MiB
gate, about two seconds).

Palette, kept deliberately small so the gag reads at thumbnail size: deep
teal sofa, golden dog with cream muzzle and chest, white fluff, warm cream
wall, and one red collar. The only text is the sign, set in a tiny 5x7
bitmap font drawn by the program itself.
