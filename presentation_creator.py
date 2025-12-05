import os
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from PIL import Image
import requests
from io import BytesIO
import logging
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from utils import get_base_dir, clean_text, load_config


# Отключение предупреждений о небезопасных запросах
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Загрузка конфигурации
config = load_config()
BASE_DIR = get_base_dir()

# Настройка логирования
LOG_LEVEL = config.get('LOGGING', 'LOG_LEVEL', fallback='INFO').upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL))

# Пути из конфигурационного файла
DATA_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'DATA_DIR'))
EXCEL_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'EXCEL_FILE'))
SUMMARY_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'SUMMARY_FILE'))
OUTPUT_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'PRESENTATION_DIR'))
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'new_presentation.pptx')
PPTEMPLATES_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'PPTEMPLATES_DIR'))

# Создание директории для выходного файла, если она не существует
os.makedirs(OUTPUT_DIR, exist_ok=True)


def get_slide_layout_by_name(presentation, layout_name):
    """Получает макет слайда по имени."""
    for layout in presentation.slide_layouts:
        if layout.name == layout_name:
            logging.info(f"Найден макет: '{layout_name}'")
            return layout
    available_layouts = [layout.name for layout in presentation.slide_layouts]
    logging.warning(f"Макет '{layout_name}' не найден. Доступные макеты: {available_layouts}")
    return None


def get_template_path(template_name):
    """Возвращает путь к файлу шаблона."""
    return os.path.join(PPTEMPLATES_DIR, f"{template_name}.pptx")


def get_alignment(alignment_text):
    """Возвращает константу выравнивания текста."""
    alignment_map = {
        'LEFT': PP_ALIGN.LEFT,
        'CENTER': PP_ALIGN.CENTER,
        'RIGHT': PP_ALIGN.RIGHT,
        'JUSTIFY': PP_ALIGN.JUSTIFY
    }
    return alignment_map.get(alignment_text.upper(), PP_ALIGN.LEFT)


def get_font_format(placeholder_name, layout=None):
    """Получает настройки шрифта для указанного плейсхолдера, с учетом макета."""
    sections_to_check = []
    if layout:
        layout_section = f'FONT_SETTINGS_{layout}'
        if config.has_section(layout_section):
            sections_to_check.append(layout_section)
    sections_to_check.append('FONT_SETTINGS')

    def get_setting(option, default=None, value_type='str'):
        for section in sections_to_check:
            if config.has_option(section, option):
                if value_type == 'str':
                    return config.get(section, option)
                elif value_type == 'float':
                    return config.getfloat(section, option)
                elif value_type == 'bool':
                    return config.getboolean(section, option)
                elif value_type == 'int':
                    return config.getint(section, option)
        return default

    font_name = get_setting(f'{placeholder_name}_Font', 'Verdana')
    font_size = get_setting(f'{placeholder_name}_Size', 16.0, 'float')
    font_bold = get_setting(f'{placeholder_name}_Bold', False, 'bool')
    font_italic = get_setting(f'{placeholder_name}_Italic', False, 'bool')
    font_underline = get_setting(f'{placeholder_name}_Underline', False, 'bool')
    alignment = get_setting(f'{placeholder_name}_Alignment', 'LEFT').upper()

    font_color_str = get_setting(f'{placeholder_name}_Color', '')
    font_color = None
    if font_color_str:
        try:
            r, g, b = map(int, font_color_str.split(','))
            font_color = RGBColor(r, g, b)
        except ValueError:
            logging.warning(f"Неверный формат цвета шрифта для {placeholder_name}: '{font_color_str}'")

    return {
        'name': font_name,
        'size': font_size,
        'bold': font_bold,
        'italic': font_italic,
        'underline': font_underline,
        'alignment': alignment,
        'color': font_color
    }


def compress_image_jpeg(img, max_width=1500, quality=99):
    """
    Сжимает/уменьшает картинку:
    1) Если ширина > max_width, уменьшаем до max_width с сохранением пропорций.
    2) Сохраняем в JPEG с указанным quality.
    Возвращает объект BytesIO для вставки в презентацию.
    """
    # Проверяем размеры
    w, h = img.size
    if w > max_width:
        ratio = max_width / float(w)
        new_height = int(h * ratio)
        # Уменьшаем
        img = img.resize((max_width, new_height), Image.LANCZOS)

    # Приводим к RGB, чтобы сохранить как JPEG
    img = img.convert('RGB')

    # Сохраняем картинку в BytesIO с нужным качеством
    compressed_io = BytesIO()
    img.save(compressed_io, format='JPEG', quality=quality, optimize=True)
    compressed_io.seek(0)
    return compressed_io


def add_image_to_slide(slide, image_path, image_prefix, row, rotate=False):
    """
    Добавление изображения на слайд с предварительным сжатием.
    """
    if pd.isna(image_path) or not image_path.strip():
        return False

    image_path = image_path.strip()
    try:
        # -- ЗАГРУЖАЕМ КАРТИНКУ (либо по URL, либо локально) как объект PIL.Image --
        if image_path.startswith(('http://', 'https://')):
            response = requests.get(image_path, verify=False)
            response.raise_for_status()
            img = Image.open(BytesIO(response.content))
        else:
            # Если путь не абсолютный, приводим его к абсолютному
            if not os.path.isabs(image_path):
                image_path = os.path.join(get_base_dir(), image_path)
            img = Image.open(image_path)

        # Поворачиваем при необходимости
        if rotate:
            # поворот на -90, expand=True, чтобы не обрезать картинку
            img = img.rotate(-90, expand=True)

        compressed_img_io = compress_image_jpeg(img, max_width=1500, quality=99)

        # Позиционирование изображения
        left = Inches(float(row.get(f'{image_prefix}Left', 1) or 1))
        top = Inches(float(row.get(f'{image_prefix}Top', 2) or 2))
        width = Inches(float(row.get(f'{image_prefix}Width', 5) or 5))
        height = Inches(float(row.get(f'{image_prefix}Height', 3) or 3))

        # Вставляем сжатое изображение
        slide.shapes.add_picture(compressed_img_io, left, top, width, height)
        return True

    except Exception as e:
        logging.error(f"Ошибка при добавлении изображения '{image_path}': {e}")
    return False


def create_presentation(continue_mode=False):
    """
    Создает или продолжает презентацию на основе данных из Excel файла.

    Args:
        continue_mode (bool): Если True, добавляет слайды к существующей презентации.
                              Если False, создает новую презентацию.
    """
    try:
        # Загрузка данных из Excel
        df = pd.read_excel(EXCEL_FILE).applymap(clean_text)

        if df.empty:
            logging.error("Нет данных для создания презентации.")
            return

        # Продолжение существующей презентации
        if continue_mode:
            if not os.path.exists(OUTPUT_FILE):
                logging.error("Файл презентации не найден для продолжения.")
                return

            # Открываем существующую презентацию
            prs = Presentation(OUTPUT_FILE)
            existing_slides_count = len(prs.slides)
            processed_rows = existing_slides_count - 2 if existing_slides_count > 2 else 0
            df_to_process = df.iloc[processed_rows:]
            if df_to_process.empty:
                logging.info("Нет новых данных для добавления в презентацию.")
                return
            logging.info(f"Найдено {len(df_to_process)} новых строк для добавления в презентацию.")

        # Создание новой презентации
        else:
            # Создание новой презентации из шаблона
            template_name = df.iloc[0].get('Шаблон')
            if pd.isna(template_name):
                logging.error("Не указан шаблон в данных.")
                return
            template_path = get_template_path(template_name)
            if not os.path.exists(template_path):
                logging.error(f"Шаблон '{template_name}' не найден по пути '{template_path}'.")
                return
            prs = Presentation(template_path)
            df_to_process = df

            # Создание титульного слайда
            summary_df = pd.read_excel(SUMMARY_FILE).fillna('')
            if not summary_df.empty:
                division = summary_df.iloc[0].get('Дивизион', '')
                month = summary_df.iloc[0].get('Месяц', '')
                year = summary_df.iloc[0].get('Год', '')

                # Добавление обложки
                cover_layout = get_slide_layout_by_name(prs, 'Обложка темно-синяя')
                if cover_layout is None:
                    cover_layout = prs.slide_layouts[0]
                cover_slide = prs.slides.add_slide(cover_layout)

                # Заполнение титульного слайда
                placeholders = {shape.placeholder_format.idx: shape for shape in cover_slide.placeholders}
                # Обновление плейсхолдеров на основе индексов или имен
                # Предполагается, что индексы плейсхолдеров известны
                title_placeholder = placeholders.get(11)
                if title_placeholder:
                    title_placeholder.text = "МАНИПУЛЯЦИИ ТП ПРИ РАБОТЕ С «ФОТОПОЛКОЙ»"
                    title_font = title_placeholder.text_frame.paragraphs[0].runs[0].font
                    title_font.name = 'Verdana'
                    title_font.size = Pt(48)
                    title_font.bold = True

                division_placeholder = placeholders.get(12)
                if division_placeholder:
                    division_placeholder.text = f"Дивизион {division}"
                    division_font = division_placeholder.text_frame.paragraphs[0].runs[0].font
                    division_font.name = 'Verdana'
                    division_font.size = Pt(28)

                date_placeholder = placeholders.get(13)
                if date_placeholder:
                    date_placeholder.text = f"{month} {year}"
                    date_font = date_placeholder.text_frame.paragraphs[0].runs[0].font
                    date_font.name = 'Verdana'
                    date_font.size = Pt(16)

                # Создание второго слайда со списком ТП
                df_sorted = df.sort_values(by='ОП')
                grouped = df_sorted.groupby('ОП')['Title 1'].apply(list).reset_index(name='names')
                second_slide_layout = get_slide_layout_by_name(prs, 'ФИО ТП') or prs.slide_layouts[0]
                second_slide = prs.slides.add_slide(second_slide_layout)
                # Поиск текстового поля для добавления содержимого
                text_frame = None
                for shape in second_slide.shapes:
                    if shape.has_text_frame:
                        text_frame = shape.text_frame
                        break
                if text_frame:
                    text_frame.clear()
                    for _, row_group in grouped.iterrows():
                        # Добавление заголовка ОП
                        p = text_frame.add_paragraph()
                        p.text = f"ОП {row_group['ОП']}"
                        p.font.name = 'Verdana'
                        p.font.bold = True
                        p.font.size = Pt(14)
                        # Добавление списка ТП
                        for name in row_group['names']:
                            p = text_frame.add_paragraph()
                            p.text = name
                            p.font.name = 'Verdana'
                            p.font.size = Pt(12)
                else:
                    logging.warning("Не найдено текстовое поле на втором слайде для добавления списка ТП.")

        # Добавление слайдов с данными
        for _, row in df_to_process.iterrows():
            layout_name = row.get('Макет', '')
            slide_layout = get_slide_layout_by_name(prs, layout_name) or prs.slide_layouts[0]
            slide = prs.slides.add_slide(slide_layout)
            current_layout = layout_name

            # Заполнение текстовых плейсхолдеров
            placeholders = {shape.name: shape for shape in slide.placeholders}
            for placeholder_name in df.columns:
                placeholder = placeholders.get(placeholder_name)
                if placeholder and placeholder.has_text_frame:
                    text = clean_text(str(row.get(placeholder_name, '') or ''))
                    text_frame = placeholder.text_frame
                    text_frame.clear()
                    p = text_frame.paragraphs[0]
                    run = p.add_run()
                    run.text = text

                    # Применение форматирования шрифта
                    format_settings = get_font_format(placeholder_name, layout=current_layout)
                    font = run.font
                    font.name = format_settings['name']
                    font.size = Pt(format_settings['size'])
                    font.bold = format_settings['bold']
                    font.italic = format_settings['italic']
                    font.underline = format_settings['underline']
                    if format_settings['color']:
                        font.color.rgb = format_settings['color']
                    p.alignment = get_alignment(format_settings['alignment'])

            # Добавление изображений в зависимости от макета
            if layout_name in ['Восемь фото, две ТТ']:
                num_images = 8
            elif layout_name in ['Четыре фото, две ТТ', 'Четыре фото, четыре ТТ']:
                num_images = 4
            elif layout_name in ['Два фото, одна ТТ', 'Два фото, две ТТ', 'Два фото, четыре ТТ']:
                num_images = 2
            else:
                num_images = 1

            for i in range(1, num_images + 1):
                image_path = row.get(f'Image{i}Path', '')
                rotate = bool(row.get(f'RotateImage{i}', False))
                if image_path:
                    added = add_image_to_slide(slide, image_path, f'Image{i}', row, rotate=rotate)
                    if not added:
                        logging.error(f"Не удалось добавить изображение {i} на слайд с макетом '{layout_name}'.")

        # Сохранение презентации
        prs.save(OUTPUT_FILE)
        logging.info(f"Презентация успешно {'продолжена' if continue_mode else 'создана'}!")
        if continue_mode:
            logging.info(f"Добавлено {len(df_to_process)} новых слайдов.")

    except Exception as e:
        logging.exception(f"Произошла ошибка при {'продолжении' if continue_mode else 'создании'} презентации: {e}")
        raise e