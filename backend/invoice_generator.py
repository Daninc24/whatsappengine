from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from datetime import datetime
import io
import base64
from typing import Dict, List, Any

class InvoiceGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
    
    def setup_custom_styles(self):
        """Setup custom styles for the invoice"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#2563eb')
        ))
        
        self.styles.add(ParagraphStyle(
            name='BusinessName',
            parent=self.styles['Heading2'],
            fontSize=18,
            spaceAfter=12,
            alignment=TA_LEFT,
            textColor=colors.HexColor('#1f2937')
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading3'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#374151')
        ))
        
        self.styles.add(ParagraphStyle(
            name='InvoiceInfo',
            parent=self.styles['Normal'],
            fontSize=10,
            alignment=TA_RIGHT,
            textColor=colors.HexColor('#6b7280')
        ))
    
    def generate_invoice(self, order_data: Dict[str, Any], business_data: Dict[str, Any]) -> bytes:
        """Generate PDF invoice and return as bytes"""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        # Build the invoice content
        story = []
        
        # Header
        story.append(Paragraph("INVOICE", self.styles['CustomTitle']))
        story.append(Spacer(1, 20))
        
        # Business Information
        story.append(Paragraph(business_data.get('name', 'Business Name'), self.styles['BusinessName']))
        
        business_info = f"""
        {business_data.get('location', '')}<br/>
        WhatsApp: {business_data.get('whatsapp_number', '')}<br/>
        """
        story.append(Paragraph(business_info, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Invoice Details Table
        invoice_data = [
            ['Invoice Number:', order_data.get('invoice_number', 'N/A')],
            ['Order Number:', order_data.get('order_number', 'N/A')],
            ['Date:', datetime.utcnow().strftime('%B %d, %Y')],
            ['Status:', order_data.get('status', 'pending').title()]
        ]
        
        invoice_table = Table(invoice_data, colWidths=[2*inch, 3*inch])
        invoice_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(invoice_table)
        story.append(Spacer(1, 30))
        
        # Customer Information
        story.append(Paragraph("Bill To:", self.styles['SectionHeader']))
        customer_info = f"""
        {order_data.get('customer_name', 'N/A')}<br/>
        {order_data.get('customer_phone', 'N/A')}<br/>
        {order_data.get('delivery_address', 'N/A') if order_data.get('delivery_address') else ''}
        """
        story.append(Paragraph(customer_info, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Items Table
        story.append(Paragraph("Items:", self.styles['SectionHeader']))
        
        # Table headers
        items_data = [['Item', 'Quantity', 'Unit Price', 'Total']]
        
        # Add items
        for item in order_data.get('items', []):
            items_data.append([
                item.get('product_name', 'N/A'),
                str(item.get('quantity', 0)),
                f"{business_data.get('currency', 'KES')} {item.get('price', 0):,.2f}",
                f"{business_data.get('currency', 'KES')} {item.get('total', 0):,.2f}"
            ])
        
        # Add totals
        items_data.append(['', '', 'Subtotal:', f"{business_data.get('currency', 'KES')} {order_data.get('subtotal', 0):,.2f}"])
        if order_data.get('tax', 0) > 0:
            items_data.append(['', '', 'Tax:', f"{business_data.get('currency', 'KES')} {order_data.get('tax', 0):,.2f}"])
        items_data.append(['', '', 'Total:', f"{business_data.get('currency', 'KES')} {order_data.get('total', 0):,.2f}"])
        
        items_table = Table(items_data, colWidths=[3*inch, 1*inch, 1.5*inch, 1.5*inch])
        items_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1f2937')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            
            # Data rows
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -4), [colors.white, colors.HexColor('#f9fafb')]),
            
            # Total rows
            ('FONTNAME', (0, -3), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e5e7eb')),
            
            # Borders
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#d1d5db')),
        ]))
        
        story.append(items_table)
        story.append(Spacer(1, 30))
        
        # Payment Information
        if order_data.get('status') == 'paid':
            story.append(Paragraph("Payment Information:", self.styles['SectionHeader']))
            payment_info = "Payment Status: PAID ✓"
            story.append(Paragraph(payment_info, self.styles['Normal']))
            story.append(Spacer(1, 20))
        
        # Notes
        if order_data.get('notes'):
            story.append(Paragraph("Notes:", self.styles['SectionHeader']))
            story.append(Paragraph(order_data['notes'], self.styles['Normal']))
            story.append(Spacer(1, 20))
        
        # Footer
        footer_text = f"""
        <para alignment="center">
        <font size="8" color="#6b7280">
        Thank you for your business!<br/>
        Generated on {datetime.utcnow().strftime('%B %d, %Y at %I:%M %p UTC')}
        </font>
        </para>
        """
        story.append(Spacer(1, 30))
        story.append(Paragraph(footer_text, self.styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
    
    def generate_invoice_base64(self, order_data: Dict[str, Any], business_data: Dict[str, Any]) -> str:
        """Generate PDF invoice and return as base64 string"""
        pdf_bytes = self.generate_invoice(order_data, business_data)
        return base64.b64encode(pdf_bytes).decode('utf-8')
    
    def save_invoice(self, order_data: Dict[str, Any], business_data: Dict[str, Any], filename: str) -> bool:
        """Save invoice to file"""
        try:
            pdf_bytes = self.generate_invoice(order_data, business_data)
            with open(filename, 'wb') as f:
                f.write(pdf_bytes)
            return True
        except Exception as e:
            print(f"Error saving invoice: {e}")
            return False

# Global instance
invoice_generator = InvoiceGenerator()