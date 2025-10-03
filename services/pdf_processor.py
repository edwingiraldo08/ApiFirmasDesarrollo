import io
import fitz
from PIL import Image
from typing import Optional

class PDFProcessor:
    """Procesador de PDFs con Firmas"""
    
    @staticmethod
    def add_signature_to_pdf(
        pdf_bytes: bytes,
        signature_bytes: bytes,
        x: int,
        y: int,
        page_number: int = 0,
        width: Optional[int] = None,
        height: Optional[int] = None
    ) -> bytes:
        """Agrega firma a PDF y retorna bytes del PDF modificado"""
        
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        if page_number >= len(pdf_document):
            raise ValueError(f"Página {page_number} no existe. El PDF tiene {len(pdf_document)} páginas.")
        
        page = pdf_document[page_number]
        
        signature_image = Image.open(io.BytesIO(signature_bytes))
        
        if signature_image.mode != 'RGBA':
            signature_image = signature_image.convert('RGBA')
        
        img_buffer = io.BytesIO()
        signature_image.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        if width is None:
            width = signature_image.width // 2
        if height is None:
            height = signature_image.height // 2
        
        page_height = page.rect.height
        y_converted = page_height - y - height
        
        rect = fitz.Rect(x, y_converted, x + width, y_converted + height)
        
        page.insert_image(rect, stream=img_buffer.getvalue())
        
        output = io.BytesIO()
        pdf_document.save(output)
        pdf_document.close()
        
        return output.getvalue()
