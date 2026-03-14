import pdfplumber
import os

def extract_header_footer(pdf_path, output_dir="extracted_data", header_height_pct=0.15, footer_height_pct=0.10, extract_seal_objects=True, extract_signature_objects=True, seal_bbox=None, log_callback=None):
    """
    Extracts header, footer, and seal from a PDF.
    
    :param pdf_path: Path to the PDF file.
    :param output_dir: Directory to save extracted images.
    :param header_height_pct: Percentage of page height for header (0.0 to 1.0).
    :param footer_height_pct: Percentage of page height for footer (0.0 to 1.0).
    :param extract_seal_objects: Boolean to automatically extract image objects in the seal zone.
    :param extract_signature_objects: Boolean to automatically extract image objects in the signature zone.
    :param seal_bbox: Optional custom bounding box for the seal (x0, top, x1, bottom).
    :param log_callback: Optional function to receive log messages.
    """
    def log(message):
        if log_callback:
            log_callback(message)
        else:
            print(message)

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    log(f"Processing: {pdf_path}")
    
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            page_num = i + 1
            log(f"\n--- Page {page_num} ---")
            
            height = page.height
            width = page.width
            
            # 1. Header and Footer (Regional Crops)
            header_box = (0, 0, width, height * header_height_pct)
            footer_box = (0, height * (1 - footer_height_pct), width, height)
            
            # Extract Text
            log("Extracted Text:")
            header_text = page.within_bbox(header_box).extract_text()
            footer_text = page.within_bbox(footer_box).extract_text()
            log(f"Header:\n{header_text or '[No text found]'}")
            log(f"Footer:\n{footer_text or '[No text found]'}")
            
            # Save Crops
            try:
                page.crop(header_box).to_image(resolution=300).save(os.path.join(output_dir, f"header_page_{page_num}.png"))
                page.crop(footer_box).to_image(resolution=300).save(os.path.join(output_dir, f"footer_page_{page_num}.png"))
                log(f"Saved header/footer images for page {page_num}.")
            except Exception as e:
                log(f"Error saving header/footer: {e}")

            # 2. Seal Extraction
            # Method 1: Custom Bounding Box (Handles angled if provided as a region later, but here standard bbox)
            if seal_bbox:
                try:
                    seal_crop = page.crop(seal_bbox)
                    seal_crop.to_image(resolution=300).save(os.path.join(output_dir, f"seal_manual_page_{page_num}.png"))
                    log(f"Saved manual seal crop for page {page_num}.")
                except Exception as e:
                    log(f"Error saving manual seal crop: {e}")

            # Method 2: Automatic Image Object Detection (Seal/Signatures)
            if extract_seal_objects or extract_signature_objects:
                # Seal Zone: Middle of the page
                # Signature Zone: Lower middle, above footer
                seal_zone = (0.2 * height, 0.6 * height)
                sig_zone = (0.6 * height, 0.9 * height)
                
                for j, img in enumerate(page.images):
                    is_seal = extract_seal_objects and (seal_zone[0] < img['top'] < seal_zone[1])
                    is_sig = extract_signature_objects and (sig_zone[0] < img['top'] < sig_zone[1])
                    
                    if is_seal or is_sig:
                        try:
                            # Skip if it's the whole page background
                            if img['width'] > 0.9 * width and img['height'] > 0.9 * height:
                                continue
                                
                            img_bbox = (img['x0'], img['top'], img['x1'], img['bottom'])
                            prefix = "seal" if is_seal else "signature"
                            page.crop(img_bbox).to_image(resolution=300).save(os.path.join(output_dir, f"auto_{prefix}_{j}_page_{page_num}.png"))
                            log(f"Detected and saved {prefix} object {j} at {img_bbox}")
                        except Exception as e:
                            log(f"Error saving auto object {j}: {e}")

def save_angled_seal(page, p1, p2, p3, output_path):
    """
    Saves an angled crop from the page.
    Assumes p1 is top-left-ish, p2 is top-right-ish (defines width and angle), 
    and p3 is bottom-left-ish (defines height).
    """
    import math
    from PIL import Image, ImageOps
    
    # Calculate angle and distances in PDF points
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    angle = math.degrees(math.atan2(dy, dx))
    
    dist_w = math.sqrt(dx**2 + dy**2)
    dist_h = math.sqrt((p3[0] - p1[0])**2 + (p3[1] - p1[1])**2)
    
    if dist_w == 0 or dist_h == 0:
        return

    # Center of the parallelogram in PDF points
    p4_x = p2[0] + p3[0] - p1[0]
    p4_y = p2[1] + p3[1] - p1[1]
    center_x = (p1[0] + p2[0] + p3[0] + p4_x) / 4
    center_y = (p1[1] + p2[1] + p3[1] + p4_y) / 4
    
    # We need a square area large enough to rotate the diagonal
    diag = math.sqrt(dist_w**2 + dist_h**2)
    padding_factor = 1.2
    max_dim = diag * padding_factor
    
    # Initial bbox in PDF points
    x0, y0, x1, y1 = center_x - max_dim/2, center_y - max_dim/2, center_x + max_dim/2, center_y + max_dim/2
    
    # Target resolution: 300 DPI
    res = 300
    scale = res / 72.0
    
    # Adjust for page boundaries by rendering a slightly different area if needed 
    # but the easiest is to crop what we can and then pad the PIL image.
    safe_x0 = max(0, x0)
    safe_y0 = max(0, y0)
    safe_x1 = min(page.width, x1)
    safe_y1 = min(page.height, y1)
    
    img = page.crop((safe_x0, safe_y0, safe_x1, safe_y1)).to_image(resolution=res).original
    
    # Pad to maintain the center
    # New size in pixels should be max_dim * scale
    target_size = int(max_dim * scale)
    pad_left = int((safe_x0 - x0) * scale)
    pad_top = int((safe_y0 - y0) * scale)
    pad_right = target_size - img.width - pad_left
    pad_bottom = target_size - img.height - pad_top
    
    # Add padding (white)
    img_padded = ImageOps.expand(img, (pad_left, pad_top, pad_right, pad_bottom), fill="white")
    
    # Rotate
    # To straighten, we rotate back by 'angle'. 
    # Pillow.rotate rotates CCW. 
    # If angle > 0 (tilted down-right), we want to rotate CCW by -angle? 
    # Wait, if tilt is +30deg (CW), we rotate by +30 CCW to fix it. 
    # So rotate(angle) is correct.
    rotated = img_padded.rotate(angle, resample=Image.BICUBIC, expand=True)
    
    # The center of the content is the center of img_padded, 
    # and rotating around center keeps it centered.
    rw, rh = rotated.size
    w_px = int(dist_w * scale)
    h_px = int(dist_h * scale)
    
    left = (rw - w_px) // 2
    top = (rh - h_px) // 2
    rotated.crop((left, top, left + w_px, top + h_px)).save(output_path)

if __name__ == "__main__":
    pdf_file = r'd:\courses\coding\pythonCoding\header_footer_extractor\IMG_20240304_0001.pdf'
    extract_header_footer(pdf_file, header_height_pct=0.18, footer_height_pct=0.09)
