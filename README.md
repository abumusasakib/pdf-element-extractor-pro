# PDF Element Extractor Pro

This project provides a powerful Python tool and a feature-rich GUI to extract text and images of headers, footers, seals, and signatures from PDF documents. It supports multi-page navigation, interactive selection, and robust automatic detection.

## Prerequisites

- Python 3.8+
- [pdfplumber](https://github.com/jsvine/pdfplumber)
- [Pillow](https://python-pillow.org/)

## Installation

Install the required libraries using pip:

```bash
pip install pdfplumber Pillow
```

## Usage

### GUI Application (Interactive Selection)

For the best experience, including interactive selection and multi-page support, use the GUI:

```bash
python gui_app.py
```

#### Key GUI Features

- **Interactive PDF Viewer**: Zoom (20% to 500%), "Fit Page" (shortcut `F`), and smooth scrolling.
- **Page Navigation**: Browse through multi-page PDFs using `<` and `>` buttons.
- **Dual Selection Modes**: 
  - **Seal Mode (3 Points)**: For tilted stamps (Corner -> Width -> Height).
  - **Signature Mode (2 Points)**: Quick rectangle selection (Top-Left -> Bottom-Right).
- **Visual Region Highlighting**: Real-time blue highlights for header/footer boundaries.
- **Automatic Detection**: Toggles for automatic seal and signature object discovery.
- **Keyboard Shortcuts**:
  - **Navigation**: `Left`/`Right` Arrows or `PgUp`/`PgDn`.
  - **Zooming**: `+`/`-` or `Ctrl+MouseWheel`. `F` to fit page.
  - **Modes**: `1` (Seal), `2` (Signature).
  - **Actions**: `Delete` to reset current page, `Esc` to clear all, `Ctrl+Enter` to run.

### Command Line

You can also run the core extraction script directly:

```bash
python extract_header_footer.py
```

## Customization (API)

The core module can be integrated into other Python projects:

```python
from extract_header_footer import extract_header_footer

# Example: Custom heights and auto-detection settings
extract_header_footer(
    "your_file.pdf", 
    output_dir="my_results",
    header_height_pct=0.18, # 18% of page height
    footer_height_pct=0.10, # 10% of page height
    extract_seal_objects=True,
    extract_signature_objects=True
)
```

## Output Structure

Results are saved to the `extracted_data/` folder (or your chosen directory):

- `header_page_n.png`, `footer_page_n.png`: Regional crops.
- `auto_seal_j_page_n.png`: Automatically detected seals.
- `auto_signature_j_page_n.png`: Automatically detected signatures.
- `seal_angled_pn.png`: Manually selected angled seals.
- `signature_rect_pn.png`: Manually selected signature rectangles.

## File Overview

- `gui_app.py`: The main Tkinter application.
- `extract_header_footer.py`: Core logic for text extraction, object detection, and angled cropping.
