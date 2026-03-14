import pdfplumber
import sys

def inspect_pdf(file_path):
    print(f"Inspecting file: {file_path}")
    try:
        with pdfplumber.open(file_path) as pdf:
            print(f"Total pages: {len(pdf.pages)}")
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                print(f"Page {i+1} text length: {len(text) if text else 0}")
                if text:
                    print(f"Page {i+1} snippet: {repr(text[:200])}")
                
                # Check for images and layout elements
                print(f"Page {i+1} images: {len(page.images)}")
                print(f"Page {i+1} rects: {len(page.rects)}")
                print(f"Page {i+1} lines: {len(page.lines)}")
    except Exception as e:
        print(f"Error inspecting PDF: {e}")

if __name__ == "__main__":
    path = r'd:\courses\coding\pythonCoding\header_footer_extractor\IMG_20240304_0001.pdf'
    inspect_pdf(path)
