import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as ReportLabImage
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

class PDFGenerator:
    def __init__(self, output_path):
        self.output_path = output_path
        self.styles = getSampleStyleSheet()
        self._setup_styles()
        self.story = []

    def _setup_styles(self):
        """Sets up custom styles for the blog post look."""
        # Register Korean font
        # Register Korean font
        font_path = "NotoSansKR-Regular.ttf"
        if os.path.exists(font_path):
            pdfmetrics.registerFont(TTFont('NotoSansKR', font_path))
            font_name = 'NotoSansKR'
        else:
            # Fallback to AppleGothic if NotoSans not found
            apple_font = "/System/Library/Fonts/Supplemental/AppleGothic.ttf"
            if os.path.exists(apple_font):
                pdfmetrics.registerFont(TTFont('AppleGothic', apple_font))
                font_name = 'AppleGothic'
            else:
                print("Warning: Korean font not found. Text may not render correctly.")
                font_name = 'Helvetica'

        self.styles.add(ParagraphStyle(
            name='BlogText',
            parent=self.styles['Normal'],
            fontName=font_name,
            fontSize=11,
            leading=16,
            spaceAfter=12,
            alignment=TA_LEFT,
        ))
        
        self.styles.add(ParagraphStyle(
            name='BlogHeader',
            parent=self.styles['Heading1'],
            fontName=font_name,
            fontSize=18,
            leading=22,
            spaceAfter=18,
            spaceBefore=12,
            textColor='black'
        ))

    def add_text(self, text, is_header=False):
        """Adds a text paragraph to the story."""
        # Simple heuristic: if text is short and doesn't end in punctuation, treat as header
        if is_header or (len(text) < 60 and not text.strip().endswith('.')):
            style = self.styles['BlogHeader']
        else:
            style = self.styles['BlogText']
            
        # Replace newlines with <br/> for ReportLab
        formatted_text = text.replace('\n', '<br/>')
        self.story.append(Paragraph(formatted_text, style))

    def add_image(self, image_path, width=None, height=None):
        """Adds an image to the story."""
        if not os.path.exists(image_path):
            return

        # Resize logic to fit page width and height
        # Page is Letter (612x792), margins are 72.
        # Available width = 612 - 144 = 468
        # Available height = 792 - 144 = 648
        max_width = 460
        max_height = 630
        
        try:
            img = ReportLabImage(image_path)
            
            # If width/height are provided (from PDF extraction), use them as base
            # But ensure they don't exceed max dimensions
            target_width = width if width else img.drawWidth
            target_height = height if height else img.drawHeight
            
            # Check constraints
            width_ratio = max_width / target_width if target_width > max_width else 1.0
            height_ratio = max_height / target_height if target_height > max_height else 1.0
            
            scale = min(width_ratio, height_ratio)
            
            img.drawWidth = target_width * scale
            img.drawHeight = target_height * scale
                
            self.story.append(img)
            self.story.append(Spacer(1, 12))
        except Exception as e:
            print(f"Error adding image {image_path}: {e}")

    def generate(self):
        """Builds the PDF."""
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        doc.build(self.story)
