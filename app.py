from flask import Flask, render_template, request, redirect, url_for, jsonify
import pandas as pd
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from werkzeug.utils import secure_filename
from utils import (
    get_base_dir,
    ensure_directories_exist,
    ensure_excel_exists,
    clean_text,
    load_config,
    get_image_setting,
    get_image_setting_float,
    get_font_setting,
    get_font_setting_bool
)
from presentation_creator import create_presentation

# Загрузка конфигурации
config = load_config()
BASE_DIR = get_base_dir()

# Настройка логирования
LOG_FILE = os.path.join(BASE_DIR, 'app.log')
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

handler = RotatingFileHandler(LOG_FILE, maxBytes=1000000, backupCount=5)
formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

# Пути из конфигурационного файла
DATA_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'DATA_DIR'))
EXCEL_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'EXCEL_FILE'))
SUMMARY_FILE = os.path.join(DATA_DIR, config.get('PATHS', 'SUMMARY_FILE'))
TEMPLATE_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'TEMPLATE_DIR'))
STATIC_DIR = os.path.join(BASE_DIR, config.get('PATHS', 'STATIC_DIR'))

app = Flask(__name__,
            template_folder=TEMPLATE_DIR,
            static_folder=STATIC_DIR)

# Настройка логирования
LOG_LEVEL = config.get('LOGGING', 'LOG_LEVEL', fallback='INFO')
logging.basicConfig(level=getattr(logging, LOG_LEVEL))

# Убеждаемся, что необходимые директории и файлы существуют
ensure_directories_exist()
ensure_excel_exists()


@app.route('/', methods=['GET', 'POST'])
def form():
    """
    Обработчик главной формы.
    При методе POST — сохраняем данные или создаём/продолжаем презентацию.
    При методе GET — отображаем форму.
    """
    message = None
    if request.method == 'POST':
        # Кнопка создания новой презентации
        if 'create_presentation' in request.form:
            try:
                create_presentation()
                message = "Презентация успешно создана!"
            except Exception as e:
                logging.exception("Ошибка при создании презентации")
                message = f"Ошибка при создании презентации: {str(e)}"
            # Возвращаем ответ и выходим из функции
            return render_template('form.html', message=message)

        # Кнопка продолжения презентации
        elif 'continue_presentation' in request.form:
            try:
                create_presentation(continue_mode=True)
                message = "Презентация успешно продолжена!"
            except Exception as e:
                logging.exception("Ошибка при продолжении презентации")
                message = f"Ошибка при продолжении презентации: {str(e)}"
            # Возвращаем ответ и выходим из функции
            return render_template('form.html', message=message)

        # Сохранение данных из формы в файлы Excel
        try:
            # Получаем данные из формы и очищаем текст
            form_data = {key: clean_text(value) for key, value in request.form.items()}

            # Проверяем, установлена ли галочка
            search_second_case = 'search_second_case' in request.form

            # Проверяем дубликат ТП по столбцу "Код ТП" в сводной таблице
            df_summary = pd.read_excel(SUMMARY_FILE)
            if form_data['tp_code'] in df_summary['Код ТП'].values:
                raise ValueError("В данных уже имеется этот ТП")

            # Получаем выбранный шаблон
            template_name = form_data.get('template', 'Балтика')

            # Получаем выбранный макет
            layout = form_data.get('layout')

            # Получаем значения чекбоксов для поворота фотографий
            rotate_photo_tt1, rotate_photo_tt2, rotate_photo_tt3, \
                rotate_photo_tt4, rotate_photo_tt5, rotate_photo_tt6, \
                rotate_photo_tt7, rotate_photo_tt8 = [
                f'rotate_photo_tt{i}' in request.form for i in range(1, 9)
            ]

            # Определяем обязательные поля в зависимости от выбранного макета
            LAYOUT_REQUIREMENTS = {
                'Одно фото, одна ТТ': ['photo_tt1', 'info_tt1'],
                'Одно фото, две ТТ': ['photo_tt1', 'info_tt1', 'info_tt2'],
                'Одно фото, три ТТ': ['photo_tt1', 'info_tt1', 'info_tt2', 'info_tt3'],
                'Два фото, одна ТТ': ['photo_tt1', 'photo_tt2', 'info_tt1'],
                'Два фото, две ТТ': ['photo_tt1', 'photo_tt2', 'info_tt1', 'info_tt2'],
                'Два фото, четыре ТТ': ['photo_tt1', 'photo_tt2', 'info_tt1', 'info_tt2', 'info_tt3', 'info_tt4'],
                'Четыре фото, две ТТ': ['photo_tt1', 'photo_tt2', 'photo_tt3', 'photo_tt4', 'info_tt1', 'info_tt2'],
                'Четыре фото, четыре ТТ': ['photo_tt1', 'photo_tt2', 'photo_tt3', 'photo_tt4', 'info_tt1', 'info_tt2',
                                           'info_tt3', 'info_tt4'],
                'Восемь фото, две ТТ': ['photo_tt1', 'photo_tt2', 'photo_tt5', 'photo_tt6', 'info_tt1', 'info_tt2']
            }

            required_fields = ['tp_spp', 'layout', 'comment']

            try:
                required_fields.extend(LAYOUT_REQUIREMENTS[layout])
            except KeyError:
                raise ValueError("Пожалуйста, выберите макет.")

            # Проверяем наличие обязательных полей
            for field in required_fields:
                if not form_data.get(field):
                    raise ValueError(f"Поле '{field}' является обязательным.")

            # Подготовка данных для сохранения
            new_row_data = {
                'Title 1': form_data['tp_spp'],
                'Title 1_Font': get_font_setting('Title 1', 'Font', 'Verdana'),
                'Title 1_Size': float(get_font_setting('Title 1', 'Size', 18)),
                'Title 1_Bold': get_font_setting_bool('Title 1', 'Bold', False),
                'Title 1_Italic': get_font_setting_bool('Title 1', 'Italic', False),

                'Text Placeholder 3': form_data['manipulation_type'],
                'Text Placeholder 3_Font': get_font_setting('Text Placeholder 3', 'Font', 'Verdana'),
                'Text Placeholder 3_Size': float(get_font_setting('Text Placeholder 3', 'Size', 18)),
                'Text Placeholder 3_Bold': get_font_setting_bool('Text Placeholder 3', 'Bold', True),
                'Text Placeholder 3_Italic': get_font_setting_bool('Text Placeholder 3', 'Italic', False),

                'ОП': form_data.get('op', ''),

                'Шаблон': template_name,

                'Макет': form_data['layout'],  # Используем выбранный макет

                'NeedSecondCase': search_second_case,
            }

            # Общие настройки для изображений
            # Значения координат и размеров можно менять по необходимости
            image_defaults = {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5,
                'Image2Left': 4.2,
                'Image2Top': 2,
                'Image2Width': 3,
                'Image2Height': 5,
            }

            # В зависимости от макета, добавляем нужные поля
            if layout == 'Одно фото, одна ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': image_defaults['Image1Left'],
                    'Image1Top': image_defaults['Image1Top'],
                    'Image1Width': image_defaults['Image1Width'],
                    'Image1Height': image_defaults['Image1Height'],

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),

                    'Image2Path': '',
                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'RotateImage2': False,
                    'Text Placeholder 5': '',
                    'Text Placeholder 6': ''
                })
            elif layout == 'Одно фото, две ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': image_defaults['Image1Left'],
                    'Image1Top': image_defaults['Image1Top'],
                    'Image1Width': image_defaults['Image1Width'],
                    'Image1Height': image_defaults['Image1Height'],

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', 12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),

                    'Image2Path': '',
                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'RotateImage2': False,
                    'Text Placeholder 6': '',
                    'Text Placeholder 7': '',
                })
            elif layout == 'Одно фото, три ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': image_defaults['Image1Left'],
                    'Image1Top': image_defaults['Image1Top'],
                    'Image1Width': image_defaults['Image1Width'],
                    'Image1Height': image_defaults['Image1Height'],

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', 12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 6': form_data['info_tt3'],
                    'Text Placeholder 6_Font': get_font_setting('Text Placeholder 6', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 6_Size': float(get_font_setting('Text Placeholder 6', 'Size', 12, layout=layout)),
                    'Text Placeholder 6_Bold': get_font_setting_bool('Text Placeholder 6', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 6_Italic': get_font_setting_bool('Text Placeholder 6', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),

                    'Image2Path': '',
                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'RotateImage2': False,
                    'Text Placeholder 7': '',
                })
            elif layout == 'Два фото, одна ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': image_defaults['Image1Left'],
                    'Image1Top': image_defaults['Image1Top'],
                    'Image1Width': image_defaults['Image1Width'],
                    'Image1Height': image_defaults['Image1Height'],

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': image_defaults['Image2Left'],
                    'Image2Top': image_defaults['Image2Top'],
                    'Image2Width': image_defaults['Image2Width'],
                    'Image2Height': image_defaults['Image2Height'],

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),
                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'Text Placeholder 5': '',
                    'Text Placeholder 6': '',
                    'Text Placeholder 7': '',
                })
            elif layout == 'Два фото, две ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': image_defaults['Image1Left'],
                    'Image1Top': image_defaults['Image1Top'],
                    'Image1Width': image_defaults['Image1Width'],
                    'Image1Height': image_defaults['Image1Height'],

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': image_defaults['Image2Left'],
                    'Image2Top': image_defaults['Image2Top'],
                    'Image2Width': image_defaults['Image2Width'],
                    'Image2Height': image_defaults['Image2Height'],

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', 12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),
                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'Text Placeholder 6': '',
                    'Text Placeholder 7': '',
                })
            elif layout == 'Два фото, четыре ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': float(get_image_setting_float('ImageLeft', 1, layout=layout)),
                    'Image1Top': float(get_image_setting_float('ImageTop', 2, layout=layout)),
                    'Image1Width': float(get_image_setting_float('ImageWidth', 3, layout=layout)),
                    'Image1Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': float(get_image_setting_float('Image2Left', 7, layout=layout)),
                    'Image2Top': float(get_image_setting_float('Image2Top', 2, layout=layout)),
                    'Image2Width': float(get_image_setting_float('Image2Width', 3, layout=layout)),
                    'Image2Height': float(get_image_setting_float('Image2Height', 4, layout=layout)),

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana',layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False, layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False, layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False, layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False, layout=layout),

                    'Text Placeholder 6': form_data['info_tt3'],
                    'Text Placeholder 6_Font': get_font_setting('Text Placeholder 6', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 6_Size': float(get_font_setting('Text Placeholder 6', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 6_Bold': get_font_setting_bool('Text Placeholder 6', 'Bold', False, layout=layout),
                    'Text Placeholder 6_Italic': get_font_setting_bool('Text Placeholder 6', 'Italic', False, layout=layout),

                    'Text Placeholder 7': form_data['info_tt4'],
                    'Text Placeholder 7_Font': get_font_setting('Text Placeholder 7', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 7_Size': float(get_font_setting('Text Placeholder 7', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 7_Bold': get_font_setting_bool('Text Placeholder 7', 'Bold', False, layout=layout),
                    'Text Placeholder 7_Italic': get_font_setting_bool('Text Placeholder 7', 'Italic', False, layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False, layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False, layout=layout),

                    'Image3Path': '',
                    'Image4Path': '',
                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                })
            elif layout == 'Четыре фото, две ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': float(get_image_setting_float('ImageLeft', 1, layout=layout)),
                    'Image1Top': float(get_image_setting_float('ImageTop', 2, layout=layout)),
                    'Image1Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image1Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': float(get_image_setting_float('Image2Left', 3.1, layout=layout)),
                    'Image2Top': float(get_image_setting_float('Image2Top', 2, layout=layout)),
                    'Image2Width': float(get_image_setting_float('Image2Width', 2, layout=layout)),
                    'Image2Height': float(get_image_setting_float('Image2Height', 4, layout=layout)),

                    'Image3Path': form_data['photo_tt3'],
                    'RotateImage3': rotate_photo_tt3,
                    'Image3Left': float(get_image_setting_float('ImageLeft', 5.3, layout=layout)),
                    'Image3Top': float(get_image_setting_float('ImageTop', 2, layout=layout)),
                    'Image3Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image3Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Image4Path': form_data['photo_tt4'],
                    'RotateImage4': rotate_photo_tt4,
                    'Image4Left': float(get_image_setting_float('ImageLeft', 7.4, layout=layout)),
                    'Image4Top': float(get_image_setting_float('ImageTop', 2, layout=layout)),
                    'Image4Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image4Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana',layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False, layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False, layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False, layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False, layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False, layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False, layout=layout),

                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                    'Text Placeholder 6': '',
                    'Text Placeholder 7': '',
                })
            elif layout == 'Четыре фото, четыре ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': float(get_image_setting_float('ImageLeft', 0.5, layout=layout)),
                    'Image1Top': float(get_image_setting_float('ImageTop', 1.3, layout=layout)),
                    'Image1Width': float(get_image_setting_float('ImageWidth', 2.5, layout=layout)),
                    'Image1Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': float(get_image_setting_float('Image2Left', 3.2, layout=layout)),
                    'Image2Top': float(get_image_setting_float('Image2Top', 1.3, layout=layout)),
                    'Image2Width': float(get_image_setting_float('Image2Width', 2.5, layout=layout)),
                    'Image2Height': float(get_image_setting_float('Image2Height', 4, layout=layout)),

                    'Image3Path': form_data['photo_tt3'],
                    'RotateImage3': rotate_photo_tt3,
                    'Image3Left': float(get_image_setting_float('ImageLeft', 5.9, layout=layout)),
                    'Image3Top': float(get_image_setting_float('ImageTop', 1.3, layout=layout)),
                    'Image3Width': float(get_image_setting_float('ImageWidth', 2.5, layout=layout)),
                    'Image3Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Image4Path': form_data['photo_tt4'],
                    'RotateImage4': rotate_photo_tt4,
                    'Image4Left': float(get_image_setting_float('ImageLeft', 8.6, layout=layout)),
                    'Image4Top': float(get_image_setting_float('ImageTop', 1.3, layout=layout)),
                    'Image4Width': float(get_image_setting_float('ImageWidth', 2.5, layout=layout)),
                    'Image4Height': float(get_image_setting_float('ImageHeight', 4, layout=layout)),

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana',layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False, layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False, layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False, layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False, layout=layout),

                    'Text Placeholder 6': form_data['info_tt3'],
                    'Text Placeholder 6_Font': get_font_setting('Text Placeholder 6', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 6_Size': float(get_font_setting('Text Placeholder 6', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 6_Bold': get_font_setting_bool('Text Placeholder 6', 'Bold', False, layout=layout),
                    'Text Placeholder 6_Italic': get_font_setting_bool('Text Placeholder 6', 'Italic', False, layout=layout),

                    'Text Placeholder 7': form_data['info_tt4'],
                    'Text Placeholder 7_Font': get_font_setting('Text Placeholder 7', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 7_Size': float(get_font_setting('Text Placeholder 7', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 7_Bold': get_font_setting_bool('Text Placeholder 7', 'Bold', False, layout=layout),
                    'Text Placeholder 7_Italic': get_font_setting_bool('Text Placeholder 7', 'Italic', False, layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', default_value=12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False, layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False, layout=layout),

                    'Image5Path': '',
                    'Image6Path': '',
                    'Image7Path': '',
                    'Image8Path': '',
                })
            elif layout == 'Восемь фото, две ТТ':
                new_row_data.update({
                    'Image1Path': form_data['photo_tt1'],
                    'RotateImage1': rotate_photo_tt1,
                    'Image1Left': float(get_image_setting_float('ImageLeft', 1, layout=layout)),
                    'Image1Top': float(get_image_setting_float('ImageTop', 1.9, layout=layout)),
                    'Image1Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image1Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image2Path': form_data['photo_tt2'],
                    'RotateImage2': rotate_photo_tt2,
                    'Image2Left': float(get_image_setting_float('ImageLeft', 3.3, layout=layout)),
                    'Image2Top': float(get_image_setting_float('ImageTop', 1.9, layout=layout)),
                    'Image2Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image2Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image3Path': form_data.get('photo_tt3', ''),
                    'RotateImage3': rotate_photo_tt3,
                    'Image3Left': float(get_image_setting_float('ImageLeft', 1, layout=layout)),
                    'Image3Top': float(get_image_setting_float('ImageTop', 4, layout=layout)),
                    'Image3Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image3Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image4Path': form_data.get('photo_tt4', ''),
                    'RotateImage4': rotate_photo_tt4,
                    'Image4Left': float(get_image_setting_float('ImageLeft', 3.3, layout=layout)),
                    'Image4Top': float(get_image_setting_float('ImageTop', 4, layout=layout)),
                    'Image4Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image4Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image5Path': form_data['photo_tt5'],
                    'RotateImage5': rotate_photo_tt5,
                    'Image5Left': float(get_image_setting_float('ImageLeft', 6, layout=layout)),
                    'Image5Top': float(get_image_setting_float('ImageTop', 1.9, layout=layout)),
                    'Image5Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image5Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image6Path': form_data['photo_tt6'],
                    'RotateImage6': rotate_photo_tt6,
                    'Image6Left': float(get_image_setting_float('ImageLeft', 8.3, layout=layout)),
                    'Image6Top': float(get_image_setting_float('ImageTop', 1.9, layout=layout)),
                    'Image6Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image6Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image7Path': form_data.get('photo_tt7', ''),
                    'RotateImage7': rotate_photo_tt7,
                    'Image7Left': float(get_image_setting_float('ImageLeft', 6, layout=layout)),
                    'Image7Top': float(get_image_setting_float('ImageTop', 4, layout=layout)),
                    'Image7Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image7Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Image8Path': form_data.get('photo_tt8', ''),
                    'RotateImage8': rotate_photo_tt8,
                    'Image8Left': float(get_image_setting_float('ImageLeft', 8.3, layout=layout)),
                    'Image8Top': float(get_image_setting_float('ImageTop', 4, layout=layout)),
                    'Image8Width': float(get_image_setting_float('ImageWidth', 2, layout=layout)),
                    'Image8Height': float(get_image_setting_float('ImageHeight', 2, layout=layout)),

                    'Text Placeholder 2': form_data['info_tt1'],
                    'Text Placeholder 2_Font': get_font_setting('Text Placeholder 2', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 2_Size': float(get_font_setting('Text Placeholder 2', 'Size', 12, layout=layout)),
                    'Text Placeholder 2_Bold': get_font_setting_bool('Text Placeholder 2', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 2_Italic': get_font_setting_bool('Text Placeholder 2', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 5': form_data['info_tt2'],
                    'Text Placeholder 5_Font': get_font_setting('Text Placeholder 5', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 5_Size': float(get_font_setting('Text Placeholder 5', 'Size', 12, layout=layout)),
                    'Text Placeholder 5_Bold': get_font_setting_bool('Text Placeholder 5', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 5_Italic': get_font_setting_bool('Text Placeholder 5', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 4': form_data['comment'],
                    'Text Placeholder 4_Font': get_font_setting('Text Placeholder 4', 'Font', 'Verdana', layout=layout),
                    'Text Placeholder 4_Size': float(get_font_setting('Text Placeholder 4', 'Size', 12, layout=layout)),
                    'Text Placeholder 4_Bold': get_font_setting_bool('Text Placeholder 4', 'Bold', False,
                                                                     layout=layout),
                    'Text Placeholder 4_Italic': get_font_setting_bool('Text Placeholder 4', 'Italic', False,
                                                                       layout=layout),

                    'Text Placeholder 6': '',
                    'Text Placeholder 7': '',
                })

            # Данные для сводной таблицы
            summary_row_data = {
                'Год': form_data['year'],
                'Месяц': form_data['month'],
                'Дивизион': form_data['division'],
                'ОП': form_data['op'],
                'Код МРТ': form_data['mrt_code'],
                'МРТ': form_data['mrt'],
                'Код РГТП': form_data['rg_tp_code'],
                'РГТП': form_data['rg_tp'],
                'Код ТП': form_data['tp_code'],
                'ТП': form_data['tp'],
                'Вид манипуляции': form_data['manipulation_type'],
                'Влияние': form_data['influence']
            }

            # Сохраняем данные в data.xlsx
            df_data = pd.read_excel(EXCEL_FILE)
            # Приведём столбцы к float, если это нужно
            float_cols = [
                'Image1Left', 'Image1Top', 'Image1Width', 'Image1Height',
                'Image2Left', 'Image2Top', 'Image2Width', 'Image2Height'
            ]
            for col in float_cols:
                if col in df_data.columns:
                    df_data[col] = df_data[col].astype(float)

            df_data = pd.concat([df_data, pd.DataFrame([new_row_data])], ignore_index=True)
            df_data.to_excel(EXCEL_FILE, index=False)

            # Сохраняем данные в Сводная таблица.xlsx
            df_summary = pd.read_excel(SUMMARY_FILE)
            df_summary = pd.concat([df_summary, pd.DataFrame([summary_row_data])], ignore_index=True)
            df_summary.to_excel(SUMMARY_FILE, index=False)

            message = "Данные успешно сохранены!"

        except ValueError as e:
            logging.exception("Ошибка валидации данных")
            message = f"Ошибка: {str(e)}"
        except Exception as e:
            logging.exception("Ошибка при сохранении данных")
            message = f"Ошибка при сохранении данных: {str(e)}"

    return render_template('form.html', message=message)


@app.route('/view_data')
def view_data():
    """
    Отображение таблицы с детализацией по манипуляциям (data.xlsx).
    """
    try:
        df = pd.read_excel(EXCEL_FILE)
        df = df.apply(lambda x: x.map(clean_text) if isinstance(x, pd.Series) else x)

        if 'NeedSecondCase' not in df.columns:
            df['NeedSecondCase'] = 0

        data = df[[
            'Title 1',                 # ТП/СПП
            'Text Placeholder 3',      # Вид манипуляции
            'Image1Path',              # Фото в ТТ №1
            'Image2Path',              # Фото в ТТ №2
            'Image3Path',              # Фото в ТТ №3
            'Image4Path',              # Фото в ТТ №4
            'Image5Path',              # Фото в ТТ №5
            'Image6Path',              # Фото в ТТ №6
            'Image7Path',              # Фото в ТТ №7
            'Image8Path',              # Фото в ТТ №8
            'Text Placeholder 2',      # Информация о ТТ №1
            'Text Placeholder 5',      # Информация о ТТ №2
            'Text Placeholder 6',      # Информация о ТТ №3
            'Text Placeholder 7',      # Информация о ТТ №4
            'Text Placeholder 4',      # Комментарий
            'NeedSecondCase',          # Нужно найти второй случай
            'Макет'                    # Макет
        ]].rename(columns={
            'Title 1': 'ТП/СПП',
            'Text Placeholder 3': 'Вид манипуляции',
            'Image1Path': 'Фото в ТТ №1',
            'Image2Path': 'Фото в ТТ №2',
            'Image3Path': 'Фото в ТТ №3',
            'Image4Path': 'Фото в ТТ №4',
            'Image5Path': 'Фото в ТТ №5',
            'Image6Path': 'Фото в ТТ №6',
            'Image7Path': 'Фото в ТТ №7',
            'Image8Path': 'Фото в ТТ №8',
            'Text Placeholder 2': 'Информация о ТТ №1',
            'Text Placeholder 5': 'Информация о ТТ №2',
            'Text Placeholder 6': 'Информация о ТТ №3',
            'Text Placeholder 7': 'Информация о ТТ №4',
            'Text Placeholder 4': 'Комментарий',
            'NeedSecondCase': 'Нужно найти второй случай',
            'Макет': 'Макет'
        })
        return render_template('view_data.html', data=data.to_dict('records'))
    except Exception as e:
        logging.exception("Ошибка при загрузке данных")
        return f"Ошибка при загрузке данных: {str(e)}"

@app.route('/view_summary')
def view_summary():
    """
    Отображение сводной таблицы (Сводная таблица.xlsx).
    """
    try:
        df = pd.read_excel(SUMMARY_FILE)
        df = df.apply(lambda x: x.map(clean_text) if isinstance(x, pd.Series) else x)
        data = df.to_dict('records')
        return render_template('view_summary.html', data=data)
    except Exception as e:
        logging.exception("Ошибка при загрузке сводной таблицы")
        return f"Ошибка при загрузке данных: {str(e)}"


@app.route('/delete_row/<int:index>', methods=['POST'])
def delete_row(index):
    """
    Удаление строки из data.xlsx.
    """
    try:
        df = pd.read_excel(EXCEL_FILE)
        df.drop(index, inplace=True)
        df.reset_index(drop=True, inplace=True)
        df.to_excel(EXCEL_FILE, index=False)
        return redirect('/view_data')
    except Exception as e:
        logging.exception("Ошибка при удалении строки")
        return f"Ошибка при удалении строки: {str(e)}"


@app.route('/delete_summary_row/<int:index>', methods=['POST'])
def delete_summary_row(index):
    """
    Удаление строки из Сводная таблица.xlsx.
    """
    try:
        df = pd.read_excel(SUMMARY_FILE)
        df.drop(index, inplace=True)
        df.reset_index(drop=True, inplace=True)
        df.to_excel(SUMMARY_FILE, index=False)
        return redirect('/view_summary')
    except Exception as e:
        logging.exception("Ошибка при удалении строки сводной таблицы")
        return f"Ошибка при удалении строки: {str(e)}"


@app.route('/update_row/<int:index>', methods=['POST'])
def update_row(index):
    """
    Обновление отдельной строки в data.xlsx (для таблицы манипуляций).
    """
    try:
        df = pd.read_excel(EXCEL_FILE)
        data = request.get_json()

        # Очистка данных
        data = {key: clean_text(value) for key, value in data.items()}

        # Словарь соответствия координат для каждого макета
        layout_coordinates = {
            'Одно фото, одна ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5
            },
            'Одно фото, две ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5
            },
            'Одно фото, три ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5
            },
            'Два фото, одна ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5,
                'Image2Left': 4.2,
                'Image2Top': 2,
                'Image2Width': 3,
                'Image2Height': 5
            },
            'Два фото, две ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 5,
                'Image2Left': 4.2,
                'Image2Top': 2,
                'Image2Width': 3,
                'Image2Height': 5
            },
            'Два фото, четыре ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 3,
                'Image1Height': 4,
                'Image2Left': 7,
                'Image2Top': 2,
                'Image2Width': 3,
                'Image2Height': 4
            },
            'Четыре фото, две ТТ': {
                'Image1Left': 1,
                'Image1Top': 2,
                'Image1Width': 2,
                'Image1Height': 4,
                'Image2Left': 3.1,
                'Image2Top': 2,
                'Image2Width': 2,
                'Image2Height': 4,
                'Image3Left': 5.3,
                'Image3Top': 2,
                'Image3Width': 2,
                'Image3Height': 4,
                'Image4Left': 7.4,
                'Image4Top': 2,
                'Image4Width': 2,
                'Image4Height': 4
            },
            'Четыре фото, четыре ТТ': {
                'Image1Left': 0.5,
                'Image1Top': 1.3,
                'Image1Width': 2.5,
                'Image1Height': 4,
                'Image2Left': 3.2,
                'Image2Top': 1.3,
                'Image2Width': 2.5,
                'Image2Height': 4,
                'Image3Left': 5.9,
                'Image3Top': 1.3,
                'Image3Width': 2.5,
                'Image3Height': 4,
                'Image4Left': 8.6,
                'Image4Top': 1.3,
                'Image4Width': 2.5,
                'Image4Height': 4
            },
            'Восемь фото, две ТТ': {
                'Image1Left': 1,
                'Image1Top': 1.9,
                'Image1Width': 2,
                'Image1Height': 2,
                'Image2Left': 3.3,
                'Image2Top': 1.9,
                'Image2Width': 2,
                'Image2Height': 2,
                'Image3Left': 1,
                'Image3Top': 4,
                'Image3Width': 2,
                'Image3Height': 2,
                'Image4Left': 3.3,
                'Image4Top': 4,
                'Image4Width': 2,
                'Image4Height': 2,
                'Image5Left': 6,
                'Image5Top': 1.9,
                'Image5Width': 2,
                'Image5Height': 2,
                'Image6Left': 8.3,
                'Image6Top': 1.9,
                'Image6Width': 2,
                'Image6Height': 2,
                'Image7Left': 6,
                'Image7Top': 4,
                'Image7Width': 2,
                'Image7Height': 2,
                'Image8Left': 8.3,
                'Image8Top': 4,
                'Image8Width': 2,
                'Image8Height': 2
            }
        }

        # Обновление данных в DataFrame
        df.at[index, 'Title 1'] = data['ТП/СПП']
        df.at[index, 'Text Placeholder 3'] = data['Вид манипуляции']
        df.at[index, 'Image1Path'] = data['Фото в ТТ №1']
        df.at[index, 'Image2Path'] = data['Фото в ТТ №2']
        df.at[index, 'Image3Path'] = data['Фото в ТТ №3']
        df.at[index, 'Image4Path'] = data['Фото в ТТ №4']
        df.at[index, 'Image5Path'] = data['Фото в ТТ №5']
        df.at[index, 'Image6Path'] = data['Фото в ТТ №6']
        df.at[index, 'Image7Path'] = data['Фото в ТТ №7']
        df.at[index, 'Image8Path'] = data['Фото в ТТ №8']
        df.at[index, 'Text Placeholder 2'] = data['Информация о ТТ №1']
        df.at[index, 'Text Placeholder 5'] = data['Информация о ТТ №2']
        df.at[index, 'Text Placeholder 6'] = data['Информация о ТТ №3']
        df.at[index, 'Text Placeholder 7'] = data['Информация о ТТ №4']
        df.at[index, 'Text Placeholder 4'] = data['Комментарий']
        df.at[index, 'Макет'] = data['Макет']

        # Обновляем координаты на основе выбранного макета
        layout = data['Макет']
        if layout in layout_coordinates:
            for coord_key, coord_value in layout_coordinates[layout].items():
                df.at[index, coord_key] = coord_value

        # Сохраняем чекбокс "Нужно найти второй случай"
        need_second_case_str = data.get('Нужно найти второй случай', 'false')
        need_second_case_value = str(need_second_case_str).lower() in ['true', '1', 'yes']
        df.at[index, 'NeedSecondCase'] = 1 if need_second_case_value else 0

        df.to_excel(EXCEL_FILE, index=False)
        return jsonify({'status': 'success'})
    except Exception as e:
        logging.exception("Ошибка при обновлении строки")
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/update_summary_row/<int:index>', methods=['POST'])
def update_summary_row(index):
    """
    Обновление отдельной строки в Сводная таблица.xlsx.
    """
    try:
        df = pd.read_excel(SUMMARY_FILE)
        data = request.get_json()

        # Очистка данных и приведение типов
        data = {key: clean_text(value) for key, value in data.items()}

        # Явное приведение типов для числовых полей
        if 'Год' in data:
            data['Год'] = int(data['Год'])

        # Обновление данных строки с учетом типов
        for key in data.keys():
            if key in df.columns:
                # Получаем тип данных колонки
                column_dtype = df[key].dtype
                # Преобразуем значение к нужному типу перед записью
                if pd.api.types.is_numeric_dtype(column_dtype):
                    df.at[index, key] = pd.to_numeric(data[key])
                else:
                    df.at[index, key] = data[key]

        df.to_excel(SUMMARY_FILE, index=False)
        return jsonify({'status': 'success'})
    except Exception as e:
        logging.exception("Ошибка при обновлении строки сводной таблицы")
        return jsonify({'status': 'error', 'message': str(e)})


if __name__ == '__main__':
    try:
        from waitress import serve

        print(f"Сервер запущен на http://{config.get('DEFAULT', 'HOST')}:{config.getint('DEFAULT', 'PORT')}")
        serve(app, host=config.get('DEFAULT', 'HOST'), port=config.getint('DEFAULT', 'PORT'))
    except Exception as e:
        logging.exception("Исключение в основном блоке")
        input("Произошла ошибка. Нажмите Enter для выхода.")
