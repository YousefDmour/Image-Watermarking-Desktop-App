# Automatic Image Watermarking

A small Tkinter desktop app for adding a text or logo watermark to one image or a batch of photos. It saves watermarked copies in a folder you choose and does not replace the source images or existing output files.

## Requirements

- Python 3.10 or newer
- Tkinter (included with most standard Python installations)
- Pillow

Install Pillow:

```powershell
python -m pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

Add images, choose text or a logo, adjust the size, opacity, and position, then choose an output folder and select **Apply to all images**. Bottom-right is the default placement. When a destination name already exists, the app adds a numeric suffix instead of overwriting it.

Supported input formats: BMP, JPEG, PNG, TIFF, and WebP. The output retains the input image format; animated images are not supported.

## Tests

```powershell
python -m unittest discover -s tests
```
