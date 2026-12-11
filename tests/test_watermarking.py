import tempfile
import unittest
from pathlib import Path

from PIL import Image

from watermarking import (
    apply_logo_watermark,
    apply_text_watermark,
    unique_output_path,
    watermark_file,
)


class WatermarkingTests(unittest.TestCase):
    def test_text_watermark_is_applied_near_bottom_right(self) -> None:
        image = Image.new("RGB", (160, 90), "black")

        result = apply_text_watermark(
            image, "site.test", font_size=18, opacity=100, margin=8
        )

        changed_pixels = [
            (x, y)
            for y in range(image.height)
            for x in range(image.width)
            if result.getpixel((x, y)) != (0, 0, 0, 255)
        ]
        self.assertTrue(changed_pixels)
        self.assertGreater(min(x for x, _ in changed_pixels), 40)
        self.assertGreater(min(y for _, y in changed_pixels), 35)

    def test_logo_watermark_respects_transparency_and_position(self) -> None:
        image = Image.new("RGB", (80, 60), "black")
        with tempfile.TemporaryDirectory() as temp_dir:
            logo_path = Path(temp_dir) / "logo.png"
            logo = Image.new("RGBA", (12, 12), (255, 0, 0, 255))
            logo.save(logo_path)

            result = apply_logo_watermark(
                image, logo_path, scale=50, opacity=50, margin=4
            )

        pixel = result.getpixel((65, 45))
        self.assertGreater(pixel[0], 0)
        self.assertLess(pixel[0], 255)
        self.assertEqual(pixel[1:3], (0, 0))

    def test_watermark_file_saves_copy_and_unique_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "photo.png"
            output_dir = Path(temp_dir) / "output"
            Image.new("RGB", (80, 50), "navy").save(source)

            first = unique_output_path(source, output_dir)
            self.assertEqual(first.name, "photo_watermarked.png")
            first.parent.mkdir()
            first.write_bytes(b"already exists")
            with self.assertRaises(FileExistsError):
                watermark_file(source, first, mode="text", text="site.test")
            self.assertEqual(first.read_bytes(), b"already exists")
            second = unique_output_path(source, output_dir)
            self.assertEqual(second.name, "photo_watermarked_2.png")

            saved = watermark_file(
                source,
                second,
                mode="text",
                text="example.com",
                font_size=12,
            )

            self.assertTrue(saved.is_file())
            self.assertTrue(source.is_file())
            with Image.open(saved) as result:
                self.assertEqual(result.size, (80, 50))
                self.assertEqual(result.format, "PNG")

    def test_empty_text_and_missing_logo_are_rejected(self) -> None:
        image = Image.new("RGB", (40, 30), "white")
        with self.assertRaises(ValueError):
            apply_text_watermark(image, "  ")
        with self.assertRaises(ValueError):
            watermark_file("image.png", "output.png", mode="logo")


if __name__ == "__main__":
    unittest.main()
