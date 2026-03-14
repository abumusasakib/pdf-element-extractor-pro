import pdfplumber

def find_objects(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]
        print(f"Page size: {page.width}x{page.height}")
        print(f"Images: {len(page.images)}")
        for i, obj in enumerate(page.images):
            print(f"Image {i}: {obj.get('x0')}, {obj.get('top')}, {obj.get('x1')}, {obj.get('bottom')}")
        
        print(f"Curves: {len(page.curves)}")
        # If no images, maybe the seal is a set of curves
        if len(page.curves) > 0:
            # Just print the first few
            for i, obj in enumerate(page.curves[:5]):
                print(f"Curve {i}: {obj.get('x0')}, {obj.get('top')}, {obj.get('x1')}, {obj.get('bottom')}")

if __name__ == "__main__":
    find_objects(r'd:\courses\coding\pythonCoding\header_footer_extractor\IMG_20240304_0001.pdf')
