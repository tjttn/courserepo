# -*- coding: utf-8 -*-
from fpdf import FPDF
from datetime import datetime
import io

class PDF(FPDF):
    def __init__(self):
        super().__init__()
        # Добавляем шрифт DejaVu с поддержкой кириллицы
        self.add_font('DejaVu', '', '/Users/tjttn/Library/Fonts/DejaVuSans.ttf', uni=True)
        self.add_font('DejaVu', 'B', '/Users/tjttn/Library/Fonts/DejaVuSans-Bold.ttf', uni=True)
    
    def header(self):
        self.set_font('DejaVu', 'B', 16)
        self.set_text_color(0, 137, 123)
        self.cell(0, 10, 'Отчёт по парковке', 0, 1, 'C')
        self.set_font('DejaVu', '', 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, f'Дата: {datetime.now().strftime("%d.%m.%Y %H:%M:%S")}', 0, 1, 'C')
        self.ln(10)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('DejaVu', '', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Стр. {self.page_no()}', 0, 0, 'C')

def generate_report_pdf(data, period):
    pdf = PDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Заголовки таблицы
    pdf.set_font('DejaVu', 'B', 10)
    pdf.set_fill_color(224, 242, 241)  # #e0f2f1
    pdf.set_text_color(0, 105, 92)  # #00695c
    
    # Ширина колонок
    col_widths = [80, 40, 40, 40]
    
    # Заголовки
    headers = ['ФИО водителя', 'Баланс (мин)', 'Гос. номер', 'Штрафное время']
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 10, header, 1, 0, 'C', 1)
    pdf.ln()
    
    # Данные
    pdf.set_font('DejaVu', '', 9)
    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    
    total_balance = 0
    
    for row in data:
        full_name = row.get('full_name', '-').strip() or '-'
        time_balance = f"{float(row.get('time_ballance', 0)):.0f}"
        car_number = row.get('car_number', '-') or '-'
        fine_time = str(row.get('fine_time', '-')) if row.get('fine_time') else '-'
        
        # Обрезаем длинные имена
        if len(full_name) > 35:
            full_name = full_name[:32] + '...'
        
        pdf.cell(col_widths[0], 8, full_name, 1, 0, 'L')
        pdf.cell(col_widths[1], 8, time_balance, 1, 0, 'C')
        pdf.cell(col_widths[2], 8, car_number, 1, 0, 'C')
        pdf.cell(col_widths[3], 8, fine_time, 1, 0, 'C')
        pdf.ln()
        
        try:
            total_balance += float(row.get('time_ballance', 0))
        except:
            pass
    
    # Итоговая строка
    pdf.set_font('DejaVu', 'B', 9)
    pdf.set_text_color(0, 137, 123)
    pdf.cell(col_widths[0] + col_widths[1], 8, 'ИТОГО:', 1, 0, 'R')
    pdf.cell(col_widths[2], 8, '', 1, 0, 'C')
    pdf.cell(col_widths[3], 8, f'{total_balance:.0f} мин', 1, 0, 'C')
    
    # Сохраняем в буфер
    output = io.BytesIO()
    pdf.output(output)
    output.seek(0)
    return output
