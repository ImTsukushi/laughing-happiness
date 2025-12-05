// Функция для включения режима редактирования
function editRow(button) {
    const row = button.closest('tr');
    const editableCells = row.querySelectorAll('.editable');
    const saveBtn = row.querySelector('.save-btn');
    const editBtn = row.querySelector('.edit-btn');

    // Делаем ячейки редактируемыми
    editableCells.forEach(cell => {
        cell.contentEditable = 'true';
        cell.classList.add('editing');
    });

    // Показываем кнопку "Сохранить" и скрываем "Изменить"
    editBtn.style.display = 'none';
    saveBtn.style.display = 'inline-block';
}

// Функция для сохранения изменений
function saveRow(button) {
    const row = button.closest('tr');
    const index = row.dataset.index;
    const editableCells = row.querySelectorAll('.editable');
    const saveBtn = row.querySelector('.save-btn');
    const editBtn = row.querySelector('.edit-btn');

    // Собираем данные из ячеек
    // ВАЖНО: индексы сдвигаются, так как появились 2 новых столбца
    const data = {
        'Год': editableCells[0].textContent.trim(),
        'Месяц': editableCells[1].textContent.trim(),
        'Дивизион': editableCells[2].textContent.trim(),
        'ОП': editableCells[3].textContent.trim(),
        'Код МРТ': editableCells[4].textContent.trim(),
        'МРТ': editableCells[5].textContent.trim(),
        'Код РГТП': editableCells[6].textContent.trim(),
        'РГТП': editableCells[7].textContent.trim(),
        'Код ТП': editableCells[8].textContent.trim(),
        'ТП': editableCells[9].textContent.trim(),
        'Вид манипуляции': editableCells[10].textContent.trim(),
        'Влияние': editableCells[11].textContent.trim()
    };

    // Отправляем данные на сервер
    fetch(`/update_summary_row/${index}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.status === 'success') {
            // Отключаем редактирование
            editableCells.forEach(cell => {
                cell.contentEditable = 'false';
                cell.classList.remove('editing');
            });

            // Возвращаем кнопки в исходное состояние
            editBtn.style.display = 'inline-block';
            saveBtn.style.display = 'none';

            alert('Изменения сохранены успешно!');
        } else {
            alert('Ошибка при сохранении изменений: ' + result.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Ошибка при сохранении изменений');
    });
}
