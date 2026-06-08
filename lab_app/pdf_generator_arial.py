from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import io
import os
from datetime import datetime

# Регистрируем Arial с macOS
try:
    # Пробуем разные пути для Arial на macOS
    arial_paths = [
        '/System/Library/Fonts/Supplemental/Arial.ttf',
        '/System/Library/Fonts/Arial.ttf',
        '/Library/Fonts/Arial.ttf',
    ]
    
    font_registered = False
    for path in arial_paths:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont('Arial', path))
            print(f"Registered Arial from {path}")
            font_registered = True
            break
    
    if not font_registered:
        print("Arial not found, using Helvetica")
        FONT_NAME = 'Helvetica'
    else:
        FONT_NAME = 'Arial'
        
except Exception as e:
    print(f"Error: {e}")
    FONT_NAME = 'Helvetica'

def generate_report_pdf(data, period):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    story = []
    
    # Заголовок
    story.append(Paragraph("Отчёт по парковке", ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#00897b'), alignment=TA_CENTER)))
    story.append(Spacer(1, 12))
    
    period_text = {'day': 'За день', 'week': 'За неделю', 'month': 'За месяц', 'all': 'За всё время'}.get(period, 'За всё время')
    story.append(Paragraph(f"Период: {period_text}", styles['Normal']))
    story.append(Paragraph(f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Таблица
    table_data = [['ФИО водителя', 'Баланс (мин)', 'Гос. номер', 'Штрафное время']]
    for row in data:
        table_data.append([
            row.get('full_name', '-'),
            f"{float(row.get('time_ballance', 0)):.0f}",
            row.get('car_number', '-') or '-',
            str(row.get('fine_time', '-')) if row.get('fine_time') else '-'
        ])
    
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0f2f1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#00695c')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd')),
    ]))
    
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer
