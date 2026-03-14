import pdfplumber
import sys
import os

def detail_images(pdf_path, output_txt='image_details.txt'):
    if not os.path.exists(pdf_path):
        print(f"Error: File {pdf_path} not found.")
        return

    with pdfplumber.open(pdf_path) as pdf, open(output_txt, 'w', encoding='utf-8') as f:
        f.write(f"Image Details for: {os.path.basename(pdf_path)}\n")
        f.write("-" * 50 + "\n")
        
        for p_idx, page in enumerate(pdf.pages):
            images = page.images
            f.write(f"Page {p_idx+1}: {len(images)} images found\n")
            
            for i, img in enumerate(images):
                details = (
                    f"  Img {i}: "
                    f"x0={img['x0']:.2f}, top={img['top']:.2f}, "
                    f"x1={img['x1']:.2f}, bottom={img['bottom']:.2f}, "
                    f"w={img['width']:.2f}, h={img['height']:.2f}\n"
                )
                f.write(details)
            f.write("\n")
            
    print(f"Details saved to {output_txt}")

if __name__ == "__main__":
    default_pdf = os.path.join(os.path.dirname(__file__), 'IMG_20240304_0001.pdf')
    path = sys.argv[1] if len(sys.argv) > 1 else default_pdf
    detail_images(path)
