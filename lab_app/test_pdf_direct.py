from pdf_generator import generate_report_pdf

# Тестовые данные с русскими буквами
test_data = [
    {'full_name': 'Иванов Иван Иванович', 'time_ballance': 150.5, 'car_number': 'А123ВС777', 'fine_time': '01:30:00'},
    {'full_name': 'Петров Пётр Сергеевич', 'time_ballance': 75.0, 'car_number': 'В456КМ777', 'fine_time': None},
    {'full_name': 'Сидорова Анна Викторовна', 'time_ballance': 200.0, 'car_number': 'Е789ОР777', 'fine_time': '00:45:00'},
    {'full_name': 'Кузнецов Алексей Дмитриевич', 'time_ballance': 100.0, 'car_number': 'К321МН777', 'fine_time': '02:00:00'},
]

print("Генерируем PDF...")
pdf_buffer = generate_report_pdf(test_data, 'all')

# Сохраняем для проверки
with open('test_report.pdf', 'wb') as f:
    f.write(pdf_buffer.getbuffer())

print("PDF создан: test_report.pdf")
print("Откройте файл test_report.pdf и проверьте отображение русских букв")
