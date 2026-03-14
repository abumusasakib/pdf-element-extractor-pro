import pdfplumber

def get_full_text(file_path):
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages):
            print(f"--- Page {i+1} ---")
            text = page.extract_text()
            if text:
                print(text)
            else:
                print("[No text extracted]")

if __name__ == "__main__":
    path = r'd:\courses\coding\pythonCoding\header_footer_extractor\IMG_20240304_0001.pdf'
    get_full_text(path)
