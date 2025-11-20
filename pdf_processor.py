import fitz  # PyMuPDF
import os
import re

class PDFProcessor:
    def __init__(self, pdf_path, output_dir="output"):
        self.pdf_path = pdf_path
        self.output_dir = output_dir
        self.images_dir = os.path.join(output_dir, "images")
        os.makedirs(self.images_dir, exist_ok=True)
        self.doc = fitz.open(pdf_path)
        self.extracted_content = []

    def extract_content(self):
        """Extracts text and images from the PDF with caption-based region detection."""
        for page_num, page in enumerate(self.doc):
            # 1. Detect Figure/Table Regions based on captions
            figure_regions = self._detect_figure_regions(page)
            
            # 2. Extract Text and Filter out items inside figure regions
            blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_IMAGES)["blocks"]
            
            page_items = []
            
            # Add figure regions as items
            for i, rect in enumerate(figure_regions):
                # Render the region as an image
                image_filename = f"figure_{page_num}_{i}.png"
                image_path = os.path.join(self.images_dir, image_filename)
                
                # Render logic: 2x zoom for quality
                pix = page.get_pixmap(clip=rect, matrix=fitz.Matrix(2, 2))
                pix.save(image_path)
                
                page_items.append({
                    "type": "image",
                    "path": image_path,
                    "page": page_num,
                    "rect": rect,
                    "width": rect.width,
                    "height": rect.height,
                    "y0": rect.y0
                })

            # Process blocks
            for block in blocks:
                block_rect = fitz.Rect(block["bbox"])
                
                # Check if this block is inside any figure region
                is_inside_figure = False
                for f_rect in figure_regions:
                    # If intersection is significant, consider it inside
                    if block_rect.intersects(f_rect):
                        intersect = block_rect.intersect(f_rect)
                        # If >50% of block is inside, or if block is fully inside
                        if intersect.get_area() > 0.5 * block_rect.get_area():
                            is_inside_figure = True
                            break
                
                if is_inside_figure:
                    continue

                if block["type"] == 0:  # Text
                    text = self._extract_text_from_block(block)
                    if text:
                        page_items.append({
                            "type": "text_fragment",
                            "content": text,
                            "page": page_num,
                            "rect": block_rect,
                            "y0": block_rect.y0
                        })
                elif block["type"] == 1:  # Image
                    # Check if image is inside figure region
                    # (It should be, if our region detection is good)
                    is_inside_figure = False
                    for f_rect in figure_regions:
                        if block_rect.intersects(f_rect):
                            intersect = block_rect.intersect(f_rect)
                            if intersect.get_area() > 0.5 * block_rect.get_area():
                                is_inside_figure = True
                                break
                    
                    if not is_inside_figure:
                        self._process_image_block(block, page_num, page_items)

            # Sort all items by y0
            page_items.sort(key=lambda x: x["y0"])
            
            # Merge text fragments
            current_text = ""
            for item in page_items:
                if item["type"] == "text_fragment":
                    text = item["content"]
                    if current_text and not current_text.endswith(('.', '!', '?', ':')):
                        current_text += " " + text
                    else:
                        if current_text:
                            self.extracted_content.append({
                                "type": "text",
                                "content": current_text,
                                "page": page_num
                            })
                        current_text = text
                else:
                    # Flush text before non-text item
                    if current_text:
                        self.extracted_content.append({
                            "type": "text",
                            "content": current_text,
                            "page": page_num
                        })
                        current_text = ""
                    
                    # Add the item (image/figure)
                    self.extracted_content.append(item)
            
            # Flush final text
            if current_text:
                self.extracted_content.append({
                    "type": "text",
                    "content": current_text,
                    "page": page_num
                })
        
        return self.extracted_content

    def _detect_figure_regions(self, page):
        """Detects regions for Figures (caption below) and Tables (caption above)."""
        regions = []
        blocks = page.get_text("dict")["blocks"]
        
        # Find caption blocks
        captions = []
        for block in blocks:
            if block["type"] == 0: # Text
                text = self._extract_text_from_block(block)
                # Regex for "Figure X" or "Table X" or "Fig. X"
                if re.match(r'^(Figure|Fig\.|Table)\s+\d+', text, re.IGNORECASE):
                    captions.append({
                        "text": text,
                        "rect": fitz.Rect(block["bbox"]),
                        "type": "Table" if re.match(r'^Table', text, re.IGNORECASE) else "Figure"
                    })
        
        # For each caption, define a region
        for cap in captions:
            cap_rect = cap["rect"]
            page_rect = page.rect
            
            region_rect = fitz.Rect(cap_rect)
            
            if cap["type"] == "Figure":
                # Figure: Content is usually ABOVE the caption
                # Look for images or drawings above
                # Heuristic: Extend region upwards until we hit text or top margin
                # For simplicity, let's look at the previous N blocks or scan upwards
                
                # Let's define a search area above
                search_rect = fitz.Rect(page_rect.x0, max(0, cap_rect.y0 - 400), page_rect.x1, cap_rect.y0)
                
                # Find items in this search area
                items_in_area = []
                
                # Check drawings
                drawings = page.get_drawings()
                for d in drawings:
                    d_rect = fitz.Rect(d["rect"])
                    if d_rect.intersects(search_rect):
                        items_in_area.append(d_rect)
                
                # Check images
                # Let's use the blocks we already have
                for b in blocks:
                    b_rect = fitz.Rect(b["bbox"])
                    if b_rect.intersects(search_rect):
                        # If it's an image or drawing-like (we can't easily know if text block is part of figure, 
                        # but usually figure text is inside figure).
                        # If it's another caption, stop?
                        if b["type"] == 1: # Image
                            items_in_area.append(b_rect)
                
                # If we found items, expand region to include them
                if items_in_area:
                    top = min(r.y0 for r in items_in_area)
                    # Update region
                    region_rect.y0 = top
                    # Expand width to max found
                    region_rect.x0 = min(region_rect.x0, min(r.x0 for r in items_in_area))
                    region_rect.x1 = max(region_rect.x1, max(r.x1 for r in items_in_area))
                else:
                    # Fallback: just take a chunk above? 
                    pass

            elif cap["type"] == "Table":
                # Table: Content is usually BELOW the caption
                # Heuristic: Extend region downwards
                search_rect = fitz.Rect(page_rect.x0, cap_rect.y1, page_rect.x1, min(page_rect.y1, cap_rect.y1 + 400))
                
                items_in_area = []
                # Check drawings (tables are often lines)
                drawings = page.get_drawings()
                for d in drawings:
                    d_rect = fitz.Rect(d["rect"])
                    if d_rect.intersects(search_rect):
                        items_in_area.append(d_rect)
                
                if items_in_area:
                    bottom = max(r.y1 for r in items_in_area)
                    region_rect.y1 = bottom
                    region_rect.x0 = min(region_rect.x0, min(r.x0 for r in items_in_area))
                    region_rect.x1 = max(region_rect.x1, max(r.x1 for r in items_in_area))

            # Add some padding
            region_rect.x0 = max(page_rect.x0, region_rect.x0 - 5)
            region_rect.y0 = max(page_rect.y0, region_rect.y0 - 5)
            region_rect.x1 = min(page_rect.x1, region_rect.x1 + 5)
            region_rect.y1 = min(page_rect.y1, region_rect.y1 + 5)
            
            regions.append(region_rect)
            
        return regions

    def _extract_text_from_block(self, block):
        """Extracts and cleans text from a block."""
        text = ""
        for line in block["lines"]:
            for span in line["spans"]:
                text += span["text"] + " "
        return text.strip()

    def _process_image_block(self, block, page_num, page_items):
        """Processes an image block and adds it to items list."""
        image_bytes = block["image"]
        image_ext = block["ext"]
        image_filename = f"image_{page_num}_{block['number']}.{image_ext}"
        image_path = os.path.join(self.images_dir, image_filename)
        
        with open(image_path, "wb") as f:
            f.write(image_bytes)
        
        bbox = fitz.Rect(block["bbox"])
        
        page_items.append({
            "type": "image",
            "path": image_path,
            "filename": image_filename,
            "page": page_num,
            "width": bbox.width,
            "height": bbox.height,
            "y0": bbox.y0
        })

    def close(self):
        self.doc.close()
