"""Three consecutive near-black frames with a viewer means capture is dead."""
import io
from PIL import Image, ImageStat
_black = 0
def check(jpeg, viewers: int) -> bool:
    global _black
    if not jpeg or viewers == 0:
        _black = 0
        return True
    im = Image.open(io.BytesIO(jpeg))
    im.draft("L", (160, 160))
    mean = ImageStat.Stat(im.convert("L")).mean[0]
    _black = _black + 1 if mean < 4 else 0
    return _black < 3
