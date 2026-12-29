"""Anti-aliased drawing helpers on top of Pillow."""

import zipfile
from functools import cache
from io import BytesIO
from pathlib import Path

import matplotlib
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from common.ranks import RANK_ORDER

ASSETS = Path(__file__).parent / "assets"
# Pillow does not smooth the edges of shapes, so they are drawn on a larger mask
# and scaled down. Coordinates are in layout units; SCALE is pixels per unit.
SCALE = 2
OVERSAMPLE = 3

Box = tuple[float, float, float, float]


def rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def mix(color: str, other: str, amount: float) -> str:
    pairs = zip(rgb(color), rgb(other))
    return "#" + "".join(
        f"{round(a * (1 - amount) + b * amount):02x}" for a, b in pairs
    )


@cache
def _font(size: float, weight: int, fallback: bool) -> ImageFont.FreeTypeFont:
    if fallback:
        # Bundled with matplotlib; covers scripts that Sora does not have.
        name = "DejaVuSans-Bold.ttf" if weight >= 600 else "DejaVuSans.ttf"
        path = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / name
        return ImageFont.truetype(path, size * SCALE)
    font = ImageFont.truetype(ASSETS / "Sora.ttf", size * SCALE)
    font.set_variation_by_axes([weight])
    return font


@cache
def load_icon(name: str) -> Image.Image:
    return Image.open(ASSETS / f"icon_{name}.png").convert("RGBA")


@cache
def load_emblem(rank: str | None) -> Image.Image | None:
    """The emblem of a rank such as "Gold" or "Gold 1", if it has one."""
    name = rank.split()[0] if rank else None
    if name not in RANK_ORDER:
        return None
    return Image.open(ASSETS / f"rank_{name.lower()}.png").convert("RGBA")


@cache
def load_flag(country: str | None) -> Image.Image | None:
    if not country:
        return None
    with zipfile.ZipFile(ASSETS / "flags.zip") as flags:
        try:
            data = flags.read(f"{country.upper()}.png")
        except KeyError:
            return None
    return Image.open(BytesIO(data)).convert("RGBA")


def gradient(size: tuple[int, int], stops: list[tuple[float, str]]) -> Image.Image:
    """Vertical gradient. Two stops at the same offset give a hard edge."""
    width, height = size
    column = Image.new("RGB", (1, height))
    for y in range(height):
        offset = (y + 0.5) / height
        color = rgb(stops[-1][1])
        for (start, first), (end, second) in zip(stops, stops[1:]):
            if start <= offset < end:
                amount = (offset - start) / (end - start)
                color = rgb(mix(first, second, amount))
                break
        column.putpixel((0, y), color)
    return column.resize(size)


class Canvas:
    def __init__(self, width: int, height: int, background: str):
        self.image = Image.new("RGB", (width * SCALE, height * SCALE), background)

    def _shape(self, box: Box, draw_shape) -> tuple[Image.Image, tuple[int, int]]:
        """Mask covering ``box`` and its position in pixels.

        ``draw_shape`` receives a drawing context, a function that converts
        layout coordinates, and the number of mask pixels per layout unit.
        """
        left, top = int(box[0] * SCALE) - 4, int(box[1] * SCALE) - 4
        width = int(box[2] * SCALE) + 5 - left
        height = int(box[3] * SCALE) + 5 - top
        mask = Image.new("L", (width * OVERSAMPLE, height * OVERSAMPLE))

        def point(x, y):
            return (x * SCALE - left) * OVERSAMPLE, (y * SCALE - top) * OVERSAMPLE

        draw_shape(ImageDraw.Draw(mask), point, SCALE * OVERSAMPLE)
        return mask.resize((width, height), Image.Resampling.BOX), (left, top)

    def _fill(self, mask, position, fill, opacity: float = 1) -> None:
        """Paint a colour, or gradient stops, through the mask."""
        if opacity < 1:
            mask = mask.point(lambda value: round(value * opacity))
        if isinstance(fill, str):
            paint = Image.new("RGB", mask.size, fill)
        else:
            paint = gradient(mask.size, fill)
        self.image.paste(paint, position, mask)

    def _rounded(self, box: Box, radius: float, line: float | None = None):
        def draw_shape(draw, point, unit):
            right, bottom = point(box[2], box[3])
            draw.rounded_rectangle(
                [point(box[0], box[1]), (right - 1, bottom - 1)],
                radius * unit,
                fill=255 if line is None else None,
                outline=255 if line else None,
                width=round((line or 1) * unit),
            )

        return self._shape(box, draw_shape)

    def rectangle(self, box: Box, fill, radius=0, opacity=1, line=None) -> None:
        self._fill(*self._rounded(box, radius, line), fill, opacity)

    def horizontal_gradient(self, box: Box, start: str, end: str, radius) -> None:
        mask, position = self._rounded(box, radius)
        paint = gradient(mask.size[::-1], [(0, start), (1, end)])
        self.image.paste(paint.transpose(Image.Transpose.TRANSPOSE), position, mask)

    def glow(self, box: Box, color: str, radius: float, opacity: float) -> None:
        spread = 22

        def draw_shape(draw, point, unit):
            corners = [point(box[0], box[1]), point(box[2], box[3])]
            draw.rounded_rectangle(corners, radius * unit, fill=255)

        outer = (box[0] - spread, box[1] - spread, box[2] + spread, box[3] + spread)
        mask, position = self._shape(outer, draw_shape)
        blurred = mask.filter(ImageFilter.GaussianBlur(7 * SCALE))
        self._fill(ImageChops.subtract(blurred, mask), position, color, opacity)

    def disc(self, x: float, y: float, radius: float, color: str) -> None:
        box = (x - radius, y - radius, x + radius, y + radius)

        def draw_shape(draw, point, unit):
            draw.ellipse([point(*box[:2]), point(*box[2:])], fill=255)

        self._fill(*self._shape(box, draw_shape), color)

    def ring(self, x, y, radius, width, share: float, color: str) -> None:
        box = (x - radius, y - radius, x + radius, y + radius)

        def draw_shape(draw, point, unit):
            corners = [point(*box[:2]), point(*box[2:])]
            draw.arc(
                corners, -90, 360 * share - 90, fill=255, width=round(width * unit)
            )

        if share > 0:
            self._fill(*self._shape(box, draw_shape), color)

    def polyline(self, points, width: float, clip: Box, color_at) -> None:
        """Line whose colour depends on its height.

        ``color_at`` is a list of (y, colour) from top to bottom, each colour
        applying from that y downwards.
        """

        def draw_shape(draw, point, unit):
            pixels = [point(*p) for p in points]
            draw.line(pixels, fill=255, width=round(width * unit), joint="curve")
            cap = width / 2 * unit
            for x, y in (pixels[0], pixels[-1]):
                draw.ellipse([x - cap, y - cap, x + cap, y + cap], fill=255)

        mask, position = self._shape(clip, draw_shape)
        stops = [(0.0, color_at[0][1])]
        for (_, above), (y, below) in zip(color_at, color_at[1:]):
            offset = (y * SCALE - position[1]) / mask.height
            stops += [(offset, above), (offset, below)]
        stops.append((1.0, color_at[-1][1]))
        self._fill(mask, position, stops)

    def area(self, points, bottom: float, color: str, top_opacity: float) -> None:
        """Fill below a line, fading out towards the bottom."""
        top = min(y for _, y in points)
        left, right = points[0][0], points[-1][0]

        def draw_shape(draw, point, unit):
            outline = [*points, (right, bottom), (left, bottom)]
            draw.polygon([point(*p) for p in outline], fill=255)

        mask, position = self._shape((left, top, right, bottom), draw_shape)
        fade = Image.new("L", (1, mask.height))
        for y in range(mask.height):
            depth = ((y + position[1]) / SCALE - top) / max(bottom - top, 1)
            opacity = top_opacity * (1 - min(max(depth, 0), 1))
            fade.putpixel((0, y), round(255 * opacity))
        self._fill(ImageChops.multiply(mask, fade.resize(mask.size)), position, color)

    def clipped(self, box: Box, radius: float, draw) -> None:
        """Run ``draw``, keeping only what falls inside the rounded box."""
        original = self.image
        self.image = original.copy()
        draw()
        mask, position = self._rounded(box, radius)
        area = (*position, position[0] + mask.width, position[1] + mask.height)
        original.paste(self.image.crop(area), position, mask)
        self.image = original

    @staticmethod
    def _runs(text: str, size: float, weight: int):
        """Split the text by the font that can draw it."""
        runs: list[tuple[str, bool]] = []
        for char in text:
            # Sora covers Latin and common punctuation such as "−" and "…".
            fallback = ord(char) > 0x24F and char not in "–—…−"
            if runs and runs[-1][1] == fallback:
                runs[-1] = (runs[-1][0] + char, fallback)
            else:
                runs.append((char, fallback))
        return [(run, _font(size, weight, fallback)) for run, fallback in runs]

    def text_width(self, text, size, weight=400, spacing=0.0) -> float:
        width = sum(f.getlength(run) for run, f in self._runs(text, size, weight))
        return width / SCALE + spacing * size * len(text)

    def text(
        self, x, y, text, size, color, weight=400, align="left", spacing=0.0
    ) -> float:
        """Draw on baseline ``y`` and return the width.

        ``spacing`` is extra letter spacing relative to the font size, and
        ``color`` may be gradient stops from the top to the bottom of the digits.
        """
        width = self.text_width(text, size, weight, spacing)
        x -= {"left": 0, "right": width, "center": width / 2}[align]
        if isinstance(color, str):
            draw, ink = ImageDraw.Draw(self.image), color
        else:
            area = (
                int(x - 4),
                int(y - size * 0.8),
                int(x + width + 8),
                int(y + size / 4),
            )
            mask = Image.new("L", self.image.size)
            draw, ink = ImageDraw.Draw(mask), 255

        cursor = x
        for run, font in self._runs(text, size, weight):
            if spacing:
                for i, char in enumerate(run):
                    offset = font.getlength(run[: i + 1]) - font.getlength(char)
                    offset += spacing * size * SCALE * i
                    position = (cursor * SCALE + offset, y * SCALE)
                    draw.text(position, char, fill=ink, font=font, anchor="ls")
            else:
                position = (cursor * SCALE, y * SCALE)
                draw.text(position, run, fill=ink, font=font, anchor="ls")
            cursor += font.getlength(run) / SCALE + spacing * size * len(run)

        if not isinstance(color, str):
            pixels = tuple(value * SCALE for value in area)
            self._fill(mask.crop(pixels), pixels[:2], color)
        return width

    def picture(self, image: Image.Image, x, y, width, height, radius=0) -> None:
        size = (round(width * SCALE), round(height * SCALE))
        image = image.resize(size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        if radius:
            corners = Image.new("L", (size[0] * 4, size[1] * 4))
            ImageDraw.Draw(corners).rounded_rectangle(
                [0, 0, corners.width - 1, corners.height - 1],
                radius * SCALE * 4,
                fill=255,
            )
            corners = corners.resize(size, Image.Resampling.LANCZOS)
            alpha = ImageChops.multiply(alpha, corners)
        position = (round(x * SCALE), round(y * SCALE))
        self.image.paste(image.convert("RGB"), position, alpha)
