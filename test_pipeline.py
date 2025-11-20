import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from main import main
import sys
from unittest.mock import MagicMock

def create_dummy_pdf(filename):
    c = canvas.Canvas(filename, pagesize=letter)
    c.drawString(100, 750, "1. Introduction")
    c.drawString(100, 730, "This is a sample thesis text for testing purposes.")
    c.drawString(100, 710, "It contains some academic language that needs translation.")
    
    # Draw a vector drawing (simulating a table)
    c.setStrokeColorRGB(0, 0, 1)
    c.setLineWidth(2)
    c.rect(100, 400, 200, 50, stroke=1, fill=0)
    c.line(100, 425, 300, 425)
    c.line(200, 400, 200, 450)
    
    # Create a simple image
    from PIL import Image
    img = Image.new('RGB', (60, 30), color = 'red')
    img_path = "test_image.png"
    img.save(img_path)
    
    # Draw the image
    c.drawImage(img_path, 100, 500, width=100, height=50)
    
    # Add Caption
    c.drawString(100, 480, "Figure 1: A sample figure with caption.")
    
    c.showPage()
    c.save()
    print(f"Created dummy PDF: {filename}")
    
    # Clean up
    if os.path.exists(img_path):
        os.remove(img_path)

def test_pipeline():
    input_pdf = "dummy_thesis.pdf"
    output_dir = "test_output"
    
    # Create dummy PDF
    create_dummy_pdf(input_pdf)
    
    # Mock command line arguments
    sys.argv = ["main.py", "--input", input_pdf, "--output", output_dir]
    
    # Mock Translator to avoid API key need for testing
    sys.modules["translator"] = MagicMock()
    sys.modules["translator"].Translator.return_value.translate_text.side_effect = lambda x: f"[Translated] {x}"
    
    # Run main
    try:
        # Reload main to apply mock if needed, but here we just import it
        # Since we imported main before mocking, we might need to patch it differently
        # But let's try patching where it's used.
        
        # Actually, it's better to patch it using unittest.mock.patch
        from unittest.mock import patch
        with patch('main.Translator') as MockTranslator:
            instance = MockTranslator.return_value
            instance.translate_text.side_effect = lambda x: f"[Translated] {x}"
            main()
            
        print("Pipeline finished successfully.")
    except Exception as e:
        print(f"Pipeline failed: {e}")
        import traceback
        traceback.print_exc()

    # Check output
    output_file = os.path.join(output_dir, "translated_thesis.pdf")
    if os.path.exists(output_file):
        print(f"Output file created: {output_file}")
        # We can't easily read PDF content here without another library, 
        # but existence is a good first check.
        print("PDF generation successful.")
    else:
        print("Output file not found!")

if __name__ == "__main__":
    test_pipeline()
