from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
import io
import os
from datetime import datetime

# Регистрация шрифтов с поддержкой кириллицы
try:
    # Пытаемся загрузить системные шрифты
    pdfmetrics.registerFont(TTFont('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
except:
    # Fallback - используем стандартные шрифты
    pass

def generate_report_pdf(data, period):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Создаем стили
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#00897b'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#00695c'),
        spaceAfter=20,
        alignment=TA_LEFT
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=5
    )
    
    story = []
    
    # Заголовок
    story.append(Paragraph("Отчёт по парковке", title_style))
    story.append(Spacer(1, 12))
    
    # Информация о периоде
    period_text = {
        'day': 'За день',
        'week': 'За неделю', 
        'month': 'За месяц',
        'all': 'За всё время'
    }.get(period, 'За всё время')
    
    story.append(Paragraph(f"Период: {period_text}", normal_style))
    story.append(Paragraph(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}", normal_style))
    story.append(Spacer(1, 20))
    
    # Создаем таблицу
    table_data = [['ФИО водителя', 'Баланс времени (мин)', 'Гос. номер', 'Штрафное время']]
    
    total_balance = 0
    for row in data:
        full_name = row.get('full_name', '').strip()
        time_balance = f"{float(row.get('time_ballance', 0)):.0f}"
        car_number = row.get('car_number', '-') or '-'
        fine_time = str(row.get('fine_time', '-')) if row.get('fine_time') else '-'
        
        table_data.append([full_name, time_balance, car_number, fine_time])
        
        # Суммируем баланс
        try:
            total_balance += float(row.get('time_ballance', 0))
        except:
            pass
    
    # Добавляем итоговую строку
    table_data.append(['', 'Итого:', '', f'{total_balance:.0f} мин'])
    
    # Создаем таблицу
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0f2f1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#00695c')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -2), colors.white),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f5f5f5')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    story.append(table)
    story.append(Spacer(1, 20))
    
    # Добавляем подвал
    story.append(Paragraph("Отчёт сгенерирован автоматически системой управления парковкой", 
                          ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey, alignment=TA_CENTER)))
    
    doc.build(story)
    buffer.seek(0)
    return buffer
