# Development test, not pre-registered: does Lens' positional projection help C24's search?

Lens (Asanjan et al., 2026) removes the part of a frozen token that encodes where the patch sits in its tile. `pos_dev.py` takes that part
from the token map of an image without content (spatial mean removed, first k left singular vectors) and projects it out of the map's and the
photo's tokens before the differences of `../tokenfield.py`. Photos: the 69 photos of UAV-VisLoc flight 01 on which C24's search was
developed, so nothing here is a test result.

| k | right place first | among 5 | among 10 |
|---|---|---|---|
| 0 (C24's search) | 49 of 69 | 53 | 55 |
| 16 | 45 | 53 | 55 |
| 64 (Lens' value) | 46 | 54 | 57 |

The projection gains no photo at rank one and loses three (k = 64) or four (k = 16). C24 stays as it was. `pos_01.log` is the run's log; k = 128
was stopped before it finished.

The scripts are kept as they were run: `tokens.py` caches the photos' tokens, `retr.py` loads them, `pos_dev.py` runs the test.

```bash
export PROTO=<work>/proto OUT=<cache dir, with the three scripts in it> FL=01
STEP=6 python $OUT/tokens.py && SUB=2 python $OUT/pos_dev.py 0 64 16
```
