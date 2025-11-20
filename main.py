import argparse
import os
from pdf_processor import PDFProcessor
from translator import Translator
from pdf_generator import PDFGenerator

def main():
    parser = argparse.ArgumentParser(description="Translate Thesis PDF to Korean Blog Post PDF")
    parser.add_argument("--input", required=True, help="Path to the input PDF file")
    parser.add_argument("--output", default="output", help="Directory to save output")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.")
        return

    print(f"Processing {args.input}...")
    
    # 1. Process PDF
    processor = PDFProcessor(args.input, args.output)
    content = processor.extract_content()
    processor.close()
    print(f"Extracted {len(content)} content blocks.")

    # 2. Translate Text
    translator = Translator()
    print("Starting translation...")
    for item in content:
        if item["type"] == "text":
            # Simple heuristic to skip very short text or page numbers
            if len(item["content"]) < 5:
                item["translated_content"] = item["content"]
                continue
            
            print(f"Translating block from page {item['page']}...")
            item["translated_content"] = translator.translate_text(item["content"])

    # 3. Generate PDF Output
    output_file = os.path.join(args.output, "translated_thesis.pdf")
    print(f"Generating PDF: {output_file}")
    
    generator = PDFGenerator(output_file)
    
    for item in content:
        if item["type"] == "text":
            generator.add_text(item.get("translated_content", item["content"]))
        elif item["type"] == "image":
            generator.add_image(item["path"], width=item.get("width"), height=item.get("height"))
            
    generator.generate()
    
    print(f"Translation complete! Saved to {output_file}")

if __name__ == "__main__":
    main()
