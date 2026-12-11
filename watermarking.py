"""Image watermarking operations used by the desktop application."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

POSITIONS = (
    "bottom-right",
    "bottom-left",
    "top-right",
    "top-left",
    "center",
)

SUPPORTED_EXTENSIONS = {
    ".bmp",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}

_FORMAT_BY_EXTENSION = {
    ".bmp": "BMP",
    ".jpeg": "JPEG",
    ".jpg": "JPEG",
    ".png": "PNG",
    ".tif": "TIFF",
    ".tiff": "TIFF",
    ".webp": "WEBP",
}


def _validate_opacity(opacity: int) -> None:
    if not 0 <= opacity <= 100:
        raise ValueError("Opacity must be between 0 and 100.")


def _position(
    canvas_size: tuple[int, int],
    watermark_size: tuple[int, int],
    position: str,
    margin: int,
) -> tuple[int, int]:
    if position not in POSITIONS:
        raise ValueError(f"Position must be one of: {', '.join(POSITIONS)}.")
    if margin < 0:
        raise ValueError("Margin cannot be negative.")

    canvas_width, canvas_height = canvas_size
    watermark_width, watermark_height = watermark_size
    x_positions = {
        "left": margin,
        "right": canvas_width - watermark_width - margin,
        "center": (canvas_width - watermark_width) // 2,
    }
    y_positions = {
        "top": margin,
        "bottom": canvas_height - watermark_height - margin,
        "center": (canvas_height - watermark_height) // 2,
    }

    if position == "center":
        return x_positions["center"], y_positions["center"]
    vertical, horizontal = position.split("-")
    return x_positions[horizontal], y_positions[vertical]


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for font_name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(font_name, size=size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def apply_text_watermark(
    image: Image.Image,
    text: str,
    *,
    font_size: int = 36,
    opacity: int = 80,
    position: str = "bottom-right",
    margin: int = 16,
) -> Image.Image:
    """Return a copy of an image with a fitted text watermark."""
    if not text.strip():
        raise ValueError("Watermark text cannot be empty.")
    if font_size < 1:
        raise ValueError("Font size must be at least 1.")
    _validate_opacity(opacity)

    base = image.convert("RGBA")
    draw = ImageDraw.Draw(base)
    available_width = max(1, base.width - margin * 2)
    available_height = max(1, base.height - margin * 2)
    chosen_font = _font(font_size)
    bounds = draw.multiline_textbbox((0, 0), text, font=chosen_font, stroke_width=1)
    while (
        (bounds[2] - bounds[0] > available_width
         or bounds[3] - bounds[1] > available_height)
        and font_size > 1
    ):
        font_size -= 1
        chosen_font = _font(font_size)
        bounds = draw.multiline_textbbox((0, 0), text, font=chosen_font, stroke_width=1)

    text_width = bounds[2] - bounds[0]
    text_height = bounds[3] - bounds[1]
    x, y = _position(base.size, (text_width, text_height), position, margin)
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    alpha = round(opacity * 255 / 100)
    overlay_draw.multiline_text(
        (x - bounds[0], y - bounds[1]),
        text,
        font=chosen_font,
        fill=(255, 255, 255, alpha),
        stroke_width=1,
        stroke_fill=(0, 0, 0, alpha),
    )
    return Image.alpha_composite(base, overlay)


def apply_logo_watermark(
    image: Image.Image,
    logo_path: str | Path,
    *,
    scale: int = 20,
    opacity: int = 85,
    position: str = "bottom-right",
    margin: int = 16,
) -> Image.Image:
    """Return a copy of an image with a proportionally scaled logo watermark."""
    if not 1 <= scale <= 100:
        raise ValueError("Logo scale must be between 1 and 100.")
    _validate_opacity(opacity)
    if margin < 0:
        raise ValueError("Margin cannot be negative.")

    base = image.convert("RGBA")
    with Image.open(logo_path) as source_logo:
        logo = ImageOps.exif_transpose(source_logo).convert("RGBA")
    max_size = (
        max(1, round(base.width * scale / 100)),
        max(1, round(base.height * scale / 100)),
    )
    logo.thumbnail(max_size, Image.Resampling.LANCZOS)
    if opacity < 100:
        alpha = logo.getchannel("A").point(lambda value: round(value * opacity / 100))
        logo.putalpha(alpha)

    x, y = _position(base.size, logo.size, position, margin)
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    overlay.alpha_composite(logo, (x, y))
    return Image.alpha_composite(base, overlay)


def unique_output_path(input_path: str | Path, output_dir: str | Path) -> Path:
    """Choose a destination filename that does not overwrite an existing file."""
    source = Path(input_path)
    destination_dir = Path(output_dir)
    candidate = destination_dir / f"{source.stem}_watermarked{source.suffix.lower()}"
    suffix = 2
    while candidate.exists():
        candidate = destination_dir / (
            f"{source.stem}_watermarked_{suffix}{source.suffix.lower()}"
        )
        suffix += 1
    return candidate


def watermark_file(
    input_path: str | Path,
    output_path: str | Path,
    *,
    mode: str,
    text: str = "",
    logo_path: str | Path | None = None,
    font_size: int = 36,
    logo_scale: int = 20,
    opacity: int = 80,
    position: str = "bottom-right",
    margin: int = 16,
) -> Path:
    """Apply one watermark to an image and save it in its original format."""
    source_path = Path(input_path)
    output = Path(output_path)
    if mode not in {"text", "logo"}:
        raise ValueError("Watermark mode must be 'text' or 'logo'.")
    if mode == "logo" and logo_path is None:
        raise ValueError("Choose a logo image before processing.")
    if source_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported image extension: {source_path.suffix}")

    with Image.open(source_path) as source:
        image = ImageOps.exif_transpose(source).copy()
        image_format = source.format or _FORMAT_BY_EXTENSION[source_path.suffix.lower()]

    if mode == "text":
        result = apply_text_watermark(
            image,
            text,
            font_size=font_size,
            opacity=opacity,
            position=position,
            margin=margin,
        )
    else:
        result = apply_logo_watermark(
            image,
            logo_path,
            scale=logo_scale,
            opacity=opacity,
            position=position,
            margin=margin,
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    if image_format in {"BMP", "JPEG"}:
        result = result.convert("RGB")
    with output.open("xb") as destination:
        result.save(destination, format=image_format)
    return output
