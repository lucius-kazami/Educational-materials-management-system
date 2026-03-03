from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database import Database
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = 'okulyk_adistemelik_materialdar_baskaru_juyesi'
db = Database()


# Басты бет
@app.route('/')
def index():
    # Статистиканы алу
    materials_count = db.execute_query("SELECT COUNT(*) as count FROM material", fetch=True)[0]['count']
    subjects_count = db.execute_query("SELECT COUNT(*) as count FROM subject", fetch=True)[0]['count']
    teachers_count = db.execute_query("SELECT COUNT(*) as count FROM teacher", fetch=True)[0]['count']
    types_count = db.execute_query("SELECT COUNT(*) as count FROM material_type", fetch=True)[0]['count']
    departments_count = db.execute_query("SELECT COUNT(*) as count FROM department", fetch=True)[0]['count']

    # Последние 5 материалов
    recent_materials = db.execute_query("""
        SELECT m.*, s.name as subject_name, t.fullname as teacher_name 
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        ORDER BY m.created_at DESC LIMIT 5
    """, fetch=True)

    return render_template('index.html',
                           materials_count=materials_count,
                           subjects_count=subjects_count,
                           teachers_count=teachers_count,
                           types_count=types_count,
                           departments_count=departments_count,
                           recent_materials=recent_materials)


# ========== МАТЕРИАЛДАР ==========

@app.route('/materials')
def materials():
    sort_by = request.args.get('sort_by', 'created_at')
    search = request.args.get('search', '')
    subject_id = request.args.get('subject_id', '')
    teacher_id = request.args.get('teacher_id', '')
    type_id = request.args.get('type_id', '')
    department_id = request.args.get('department_id', '')
    year = request.args.get('year', '')
    language = request.args.get('language', '')
    status = request.args.get('status', '')
    date_filter = request.args.get('date_filter', '')

    query = """
        SELECT m.*, s.name as subject_name, t.fullname as teacher_name, 
               mt.name as type_name, d.name as department_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        LEFT JOIN material_type mt ON m.type_id = mt.id
        LEFT JOIN department d ON m.department_id = d.id
        WHERE 1=1
    """

    params = []

    if search:
        query += " AND (m.title ILIKE %s OR m.description ILIKE %s OR s.name ILIKE %s OR t.fullname ILIKE %s)"
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%', f'%{search}%'])

    if subject_id and subject_id != 'all':
        query += " AND m.subject_id = %s"
        params.append(subject_id)

    if teacher_id and teacher_id != 'all':
        query += " AND m.teacher_id = %s"
        params.append(teacher_id)

    if type_id and type_id != 'all':
        query += " AND m.type_id = %s"
        params.append(type_id)

    if department_id and department_id != 'all':
        query += " AND m.department_id = %s"
        params.append(department_id)

    if year and year != 'all':
        query += " AND m.academic_year = %s"
        params.append(year)

    if language and language != 'all':
        query += " AND m.language = %s"
        params.append(language)

    if status and status != 'all':
        query += " AND m.status = %s"
        params.append(status)

    if date_filter:
        today = datetime.now().date()
        if date_filter == 'today':
            query += " AND m.publish_date = %s"
            params.append(today)
        elif date_filter == 'week':
            week_ago = today - timedelta(days=7)
            query += " AND m.publish_date >= %s"
            params.append(week_ago)
        elif date_filter == 'month':
            month_ago = today - timedelta(days=30)
            query += " AND m.publish_date >= %s"
            params.append(month_ago)
        elif date_filter == 'year':
            year_ago = today - timedelta(days=365)
            query += " AND m.publish_date >= %s"
            params.append(year_ago)
        elif date_filter == 'old':
            year_ago = today - timedelta(days=365)
            query += " AND m.publish_date < %s"
            params.append(year_ago)

    valid_sort_columns = {
        'title': 'm.title',
        'date': 'm.publish_date',
        'created': 'm.created_at',
        'views': 'm.view_count',
        'downloads': 'm.download_count',
        'rating': 'm.average_rating',
        'subject': 's.name',
        'teacher': 't.fullname'
    }

    sort_column = valid_sort_columns.get(sort_by, 'm.created_at')
    query += f" ORDER BY {sort_column} DESC"

    materials_data = db.execute_query(query, params, fetch=True)

    # Данные для фильтров
    subjects = db.execute_query("SELECT * FROM subject ORDER BY name", fetch=True)
    teachers = db.execute_query("SELECT * FROM teacher ORDER BY fullname", fetch=True)
    types = db.execute_query("SELECT * FROM material_type ORDER BY name", fetch=True)
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    # Уникальные годы
    years = db.execute_query(
        "SELECT DISTINCT academic_year FROM material WHERE academic_year IS NOT NULL ORDER BY academic_year DESC",
        fetch=True)

    # Уникальные языки
    languages = db.execute_query("SELECT DISTINCT language FROM material WHERE language IS NOT NULL ORDER BY language",
                                 fetch=True)

    return render_template('materials.html',
                           materials=materials_data,
                           search=search,
                           sort_by=sort_by,
                           subjects=subjects,
                           teachers=teachers,
                           types=types,
                           departments=departments,
                           years=years,
                           languages=languages,
                           selected_subject=subject_id,
                           selected_teacher=teacher_id,
                           selected_type=type_id,
                           selected_department=department_id,
                           selected_year=year,
                           selected_language=language,
                           selected_status=status,
                           selected_date_filter=date_filter)


# ========== РАСШИРЕННЫЙ ПОИСК ==========

@app.route('/advanced_search')
def advanced_search():
    # Получаем все данные для поиска
    subjects = db.execute_query("SELECT * FROM subject ORDER BY name", fetch=True)
    teachers = db.execute_query("SELECT * FROM teacher ORDER BY fullname", fetch=True)
    types = db.execute_query("SELECT * FROM material_type ORDER BY name", fetch=True)
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)
    years = db.execute_query(
        "SELECT DISTINCT academic_year FROM material WHERE academic_year IS NOT NULL ORDER BY academic_year DESC",
        fetch=True)
    languages = db.execute_query("SELECT DISTINCT language FROM material WHERE language IS NOT NULL", fetch=True)

    # Добавляем таблицу keyword если она существует
    try:
        keywords = db.execute_query("SELECT * FROM keyword ORDER BY name", fetch=True)
    except:
        keywords = []

    return render_template('advanced_search.html',
                           subjects=subjects,
                           teachers=teachers,
                           types=types,
                           departments=departments,
                           years=years,
                           languages=languages,
                           keywords=keywords)


@app.route('/search_results', methods=['GET', 'POST'])
def search_results():
    if request.method == 'GET':
        # Простой поиск из верхней панели
        query_text = request.args.get('q', '')

        if not query_text:
            flash('Іздеу сөзін енгізіңіз', 'warning')
            return redirect(url_for('materials'))

        search_query = """
            SELECT m.*, s.name as subject_name, t.fullname as teacher_name, 
                   mt.name as type_name, d.name as department_name
            FROM material m
            LEFT JOIN subject s ON m.subject_id = s.id
            LEFT JOIN teacher t ON m.teacher_id = t.id
            LEFT JOIN material_type mt ON m.type_id = mt.id
            LEFT JOIN department d ON m.department_id = d.id
            WHERE m.title ILIKE %s OR m.description ILIKE %s 
                  OR s.name ILIKE %s OR t.fullname ILIKE %s
            ORDER BY m.created_at DESC
        """

        params = [f'%{query_text}%', f'%{query_text}%', f'%{query_text}%', f'%{query_text}%']
        results = db.execute_query(search_query, params, fetch=True)

        return render_template('search_results.html',
                               results=results,
                               search_params={'title': query_text},
                               count=len(results))

    else:
        # Расширенный поиск из формы
        search_params = {
            'title': request.form.get('title', ''),
            'subject_id': request.form.get('subject_id', ''),
            'teacher_id': request.form.get('teacher_id', ''),
            'type_id': request.form.get('type_id', ''),
            'department_id': request.form.get('department_id', ''),
            'year': request.form.get('year', ''),
            'language': request.form.get('language', ''),
            'date_from': request.form.get('date_from', ''),
            'date_to': request.form.get('date_to', ''),
            'keywords': request.form.getlist('keywords[]'),
            'min_rating': request.form.get('min_rating', ''),
            'min_views': request.form.get('min_views', '')
        }

        # Строим запрос
        query = """
            SELECT m.*, s.name as subject_name, t.fullname as teacher_name, 
                   mt.name as type_name, d.name as department_name
            FROM material m
            LEFT JOIN subject s ON m.subject_id = s.id
            LEFT JOIN teacher t ON m.teacher_id = t.id
            LEFT JOIN material_type mt ON m.type_id = mt.id
            LEFT JOIN department d ON m.department_id = d.id
            WHERE 1=1
        """

        params = []

        if search_params['title']:
            query += " AND (m.title ILIKE %s OR m.description ILIKE %s)"
            params.extend([f"%{search_params['title']}%", f"%{search_params['title']}%"])

        if search_params['subject_id'] and search_params['subject_id'] != 'all':
            query += " AND m.subject_id = %s"
            params.append(search_params['subject_id'])

        if search_params['teacher_id'] and search_params['teacher_id'] != 'all':
            query += " AND m.teacher_id = %s"
            params.append(search_params['teacher_id'])

        if search_params['type_id'] and search_params['type_id'] != 'all':
            query += " AND m.type_id = %s"
            params.append(search_params['type_id'])

        if search_params['department_id'] and search_params['department_id'] != 'all':
            query += " AND m.department_id = %s"
            params.append(search_params['department_id'])

        if search_params['year'] and search_params['year'] != 'all':
            query += " AND m.academic_year = %s"
            params.append(search_params['year'])

        if search_params['language'] and search_params['language'] != 'all':
            query += " AND m.language = %s"
            params.append(search_params['language'])

        if search_params['date_from']:
            query += " AND m.publish_date >= %s"
            params.append(search_params['date_from'])

        if search_params['date_to']:
            query += " AND m.publish_date <= %s"
            params.append(search_params['date_to'])

        if search_params['min_rating']:
            query += " AND m.average_rating >= %s"
            params.append(float(search_params['min_rating']))

        if search_params['min_views']:
            query += " AND m.view_count >= %s"
            params.append(int(search_params['min_views']))

        # Поиск по ключевым словам (если таблица существует)
        if search_params['keywords']:
            keyword_ids = [int(k) for k in search_params['keywords'] if k]
            if keyword_ids:
                try:
                    placeholders = ', '.join(['%s'] * len(keyword_ids))
                    query += f" AND m.id IN (SELECT material_id FROM material_keyword WHERE keyword_id IN ({placeholders}))"
                    params.extend(keyword_ids)
                except:
                    pass

        query += " ORDER BY m.created_at DESC"

        results = db.execute_query(query, params, fetch=True)

        return render_template('search_results.html',
                               results=results,
                               search_params=search_params,
                               count=len(results))


# ========== СТАТИСТИКА И АНАЛИТИКА ==========

@app.route('/stats')
def stats():
    # Общая статистика
    total_stats = db.execute_query("""
        SELECT 
            COUNT(*) as total_materials,
            COALESCE(SUM(view_count), 0) as total_views,
            COALESCE(SUM(download_count), 0) as total_downloads,
            COALESCE(AVG(average_rating), 0) as avg_rating
        FROM material
    """, fetch=True)[0]

    # Статистика по типам материалов
    type_stats = db.execute_query("""
        SELECT mt.name, COUNT(m.id) as count
        FROM material_type mt
        LEFT JOIN material m ON mt.id = m.type_id
        GROUP BY mt.id, mt.name
        ORDER BY count DESC
    """, fetch=True)

    # Статистика по кафедрам
    department_stats = db.execute_query("""
        SELECT d.name, COUNT(m.id) as materials_count,
               COUNT(DISTINCT t.id) as teachers_count
        FROM department d
        LEFT JOIN material m ON d.id = m.department_id
        LEFT JOIN teacher t ON d.id = t.department_id
        GROUP BY d.id, d.name
        ORDER BY materials_count DESC
    """, fetch=True)

    # Самые популярные материалы
    popular_materials = db.execute_query("""
        SELECT m.title, m.view_count, m.download_count, m.average_rating,
               s.name as subject_name, t.fullname as teacher_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        ORDER BY m.view_count DESC
        LIMIT 10
    """, fetch=True)

    # Статистика по годам
    year_stats = db.execute_query("""
        SELECT academic_year, COUNT(*) as count,
               COALESCE(AVG(view_count), 0) as avg_views,
               COALESCE(AVG(average_rating), 0) as avg_rating
        FROM material
        WHERE academic_year IS NOT NULL
        GROUP BY academic_year
        ORDER BY academic_year DESC
    """, fetch=True)

    return render_template('stats.html',
                           total_stats=total_stats,
                           type_stats=type_stats,
                           department_stats=department_stats,
                           popular_materials=popular_materials,
                           year_stats=year_stats)


# ========== ПРЕПОДАВАТЕЛИ И КАФЕДРЫ ==========

@app.route('/teacher_details/<int:id>')
def teacher_details(id):
    # Информация о преподавателе
    teacher = db.execute_query("""
        SELECT t.*, d.name as department_name
        FROM teacher t
        LEFT JOIN department d ON t.department_id = d.id
        WHERE t.id = %s
    """, (id,), fetch=True)

    if not teacher:
        flash('❌ Оқытушы табылмады', 'error')
        return redirect(url_for('teachers'))

    teacher = teacher[0]

    # Материалы преподавателя
    teacher_materials = db.execute_query("""
        SELECT m.*, s.name as subject_name, mt.name as type_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN material_type mt ON m.type_id = mt.id
        WHERE m.teacher_id = %s
        ORDER BY m.created_at DESC
    """, (id,), fetch=True)

    # Статистика преподавателя
    teacher_stats = db.execute_query("""
        SELECT 
            COUNT(*) as materials_count,
            COALESCE(SUM(m.view_count), 0) as total_views,
            COALESCE(SUM(m.download_count), 0) as total_downloads,
            COALESCE(AVG(m.average_rating), 0) as avg_rating
        FROM material m
        WHERE m.teacher_id = %s
    """, (id,), fetch=True)[0]

    return render_template('teacher_details.html',
                           teacher=teacher,
                           materials=teacher_materials,
                           stats=teacher_stats)


@app.route('/department_details/<int:id>')
def department_details(id):
    # Информация о кафедре
    department = db.execute_query("SELECT * FROM department WHERE id = %s", (id,), fetch=True)

    if not department:
        flash('❌ Кафедра табылмады', 'error')
        return redirect(url_for('departments'))

    department = department[0]

    # Преподаватели кафедры
    department_teachers = db.execute_query("""
        SELECT * FROM teacher 
        WHERE department_id = %s 
        ORDER BY fullname
    """, (id,), fetch=True)

    # Предметы кафедры
    department_subjects = db.execute_query("""
        SELECT * FROM subject 
        WHERE department_id = %s 
        ORDER BY name
    """, (id,), fetch=True)

    # Материалы кафедры
    department_materials = db.execute_query("""
        SELECT m.*, s.name as subject_name, t.fullname as teacher_name, mt.name as type_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        LEFT JOIN material_type mt ON m.type_id = mt.id
        WHERE m.department_id = %s
        ORDER BY m.created_at DESC
        LIMIT 20
    """, (id,), fetch=True)

    # Статистика кафедры
    department_stats = db.execute_query("""
        SELECT 
            COUNT(DISTINCT t.id) as teachers_count,
            COUNT(DISTINCT s.id) as subjects_count,
            COUNT(DISTINCT m.id) as materials_count,
            COALESCE(SUM(m.view_count), 0) as total_views
        FROM department d
        LEFT JOIN teacher t ON d.id = t.department_id
        LEFT JOIN subject s ON d.id = s.department_id
        LEFT JOIN material m ON d.id = m.department_id
        WHERE d.id = %s
        GROUP BY d.id
    """, (id,), fetch=True)[0]

    return render_template('department_details.html',
                           department=department,
                           teachers=department_teachers,
                           subjects=department_subjects,
                           materials=department_materials,
                           stats=department_stats)


# ========== ПРЕДМЕТЫ И ТИПЫ ==========

@app.route('/subject_details/<int:id>')
def subject_details(id):
    # Информация о предмете
    subject = db.execute_query("""
        SELECT s.*, d.name as department_name
        FROM subject s
        LEFT JOIN department d ON s.department_id = d.id
        WHERE s.id = %s
    """, (id,), fetch=True)

    if not subject:
        flash('❌ Пән табылмады', 'error')
        return redirect(url_for('subjects'))

    subject = subject[0]

    # Материалы по предмету
    subject_materials = db.execute_query("""
        SELECT m.*, t.fullname as teacher_name, mt.name as type_name,
               d.name as department_name
        FROM material m
        LEFT JOIN teacher t ON m.teacher_id = t.id
        LEFT JOIN material_type mt ON m.type_id = mt.id
        LEFT JOIN department d ON m.department_id = d.id
        WHERE m.subject_id = %s
        ORDER BY m.created_at DESC
    """, (id,), fetch=True)

    # Преподаватели предмета
    subject_teachers = db.execute_query("""
        SELECT DISTINCT t.*
        FROM teacher t
        JOIN material m ON t.id = m.teacher_id
        WHERE m.subject_id = %s
        ORDER BY t.fullname
    """, (id,), fetch=True)

    return render_template('subject_details.html',
                           subject=subject,
                           materials=subject_materials,
                           teachers=subject_teachers)


@app.route('/type_details/<int:id>')
def type_details(id):
    # Информация о типе
    material_type = db.execute_query("SELECT * FROM material_type WHERE id = %s", (id,), fetch=True)

    if not material_type:
        flash('❌ Материал түрі табылмады', 'error')
        return redirect(url_for('material_types'))

    material_type = material_type[0]

    # Материалы этого типа
    type_materials = db.execute_query("""
        SELECT m.*, s.name as subject_name, t.fullname as teacher_name,
               d.name as department_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        LEFT JOIN department d ON m.department_id = d.id
        WHERE m.type_id = %s
        ORDER BY m.created_at DESC
        LIMIT 50
    """, (id,), fetch=True)

    # Статистика по типу
    type_stats = db.execute_query("""
        SELECT 
            COUNT(*) as materials_count,
            COALESCE(AVG(view_count), 0) as avg_views,
            COALESCE(AVG(download_count), 0) as avg_downloads,
            COALESCE(AVG(average_rating), 0) as avg_rating
        FROM material
        WHERE type_id = %s
    """, (id,), fetch=True)[0]

    return render_template('type_details.html',
                           material_type=material_type,
                           materials=type_materials,
                           stats=type_stats)


# ========== ДИНАМИЧЕСКИЙ ПОИСК ==========

@app.route('/api/search_suggestions')
def api_search_suggestions():
    query = request.args.get('q', '')

    if not query or len(query) < 2:
        return jsonify([])

    # Поиск материалов
    materials = db.execute_query("""
        SELECT id, title as text, 'material' as type
        FROM material 
        WHERE title ILIKE %s 
        LIMIT 5
    """, [f'%{query}%'], fetch=True)

    # Поиск предметов
    subjects = db.execute_query("""
        SELECT id, name as text, 'subject' as type
        FROM subject 
        WHERE name ILIKE %s 
        LIMIT 5
    """, [f'%{query}%'], fetch=True)

    # Поиск преподавателей
    teachers = db.execute_query("""
        SELECT id, fullname as text, 'teacher' as type
        FROM teacher 
        WHERE fullname ILIKE %s 
        LIMIT 5
    """, [f'%{query}%'], fetch=True)

    results = list(materials) + list(subjects) + list(teachers)
    return jsonify(results[:10])


@app.route('/api/material_stats/<int:id>')
def api_material_stats(id):
    stats = db.execute_query("""
        SELECT view_count, download_count, average_rating
        FROM material 
        WHERE id = %s
    """, (id,), fetch=True)

    if stats:
        return jsonify(stats[0])
    return jsonify({'error': 'Material not found'}), 404


# ========== МАТЕРИАЛДЫ ҚОСУ/ӨҢДЕУ ==========

@app.route('/add_material', methods=['GET', 'POST'])
def add_material():
    if request.method == 'POST':
        title = request.form['title']
        subject_id = request.form.get('subject_id') or None
        teacher_id = request.form.get('teacher_id') or None
        type_id = request.form.get('type_id') or None
        department_id = request.form.get('department_id') or None
        publish_date = request.form.get('publish_date') or None
        description = request.form.get('description') or None
        academic_year = request.form.get('academic_year') or None
        semester = request.form.get('semester') or None
        language = request.form.get('language') or 'qazaqsha'

        query = """
            INSERT INTO material (title, subject_id, teacher_id, type_id, department_id, 
                                 publish_date, description, academic_year, semester, language)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        if db.execute_query(query, (title, subject_id, teacher_id, type_id, department_id,
                                    publish_date, description, academic_year, semester, language)):
            flash('✅ Материал сәтті қосылды', 'success')
            return redirect(url_for('materials'))
        else:
            flash('❌ Материалды қосу кезінде қате орын алды', 'error')

    subjects = db.execute_query("SELECT * FROM subject ORDER BY name", fetch=True)
    teachers = db.execute_query("SELECT * FROM teacher ORDER BY fullname", fetch=True)
    types = db.execute_query("SELECT * FROM material_type ORDER BY name", fetch=True)
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('add_material.html',
                           subjects=subjects,
                           teachers=teachers,
                           types=types,
                           departments=departments)


@app.route('/edit_material/<int:id>', methods=['GET', 'POST'])
def edit_material(id):
    if request.method == 'POST':
        title = request.form['title']
        subject_id = request.form.get('subject_id') or None
        teacher_id = request.form.get('teacher_id') or None
        type_id = request.form.get('type_id') or None
        department_id = request.form.get('department_id') or None
        publish_date = request.form.get('publish_date') or None
        description = request.form.get('description') or None
        academic_year = request.form.get('academic_year') or None
        semester = request.form.get('semester') or None
        language = request.form.get('language') or 'qazaqsha'

        query = """
            UPDATE material 
            SET title=%s, subject_id=%s, teacher_id=%s, type_id=%s, department_id=%s,
                publish_date=%s, description=%s, academic_year=%s, semester=%s, language=%s
            WHERE id=%s
        """

        if db.execute_query(query, (title, subject_id, teacher_id, type_id, department_id,
                                    publish_date, description, academic_year, semester, language, id)):
            flash('✅ Материал сәтті жаңартылды', 'success')
            return redirect(url_for('materials'))
        else:
            flash('❌ Материалды жаңарту кезінде қате орын алды', 'error')

    material = db.execute_query("SELECT * FROM material WHERE id = %s", (id,), fetch=True)
    if not material:
        flash('❌ Материал табылмады', 'error')
        return redirect(url_for('materials'))

    material = material[0]
    subjects = db.execute_query("SELECT * FROM subject ORDER BY name", fetch=True)
    teachers = db.execute_query("SELECT * FROM teacher ORDER BY fullname", fetch=True)
    types = db.execute_query("SELECT * FROM material_type ORDER BY name", fetch=True)
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('edit_material.html',
                           material=material,
                           subjects=subjects,
                           teachers=teachers,
                           types=types,
                           departments=departments)


@app.route('/delete_material/<int:id>')
def delete_material(id):
    if db.execute_query("DELETE FROM material WHERE id = %s", (id,)):
        flash('✅ Материал сәтті жойылды', 'success')
    else:
        flash('❌ Материалды жою кезінде қате орын алды', 'error')
    return redirect(url_for('materials'))


# ========== ПӘНДЕР ==========

@app.route('/subjects')
def subjects():
    query = """
        SELECT s.*, d.name as department_name 
        FROM subject s 
        LEFT JOIN department d ON s.department_id = d.id 
        ORDER BY s.name
    """
    subjects_data = db.execute_query(query, fetch=True)

    # Для формы добавления
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('subjects.html', subjects=subjects_data, departments=departments)


@app.route('/add_subject', methods=['POST'])
def add_subject():
    name = request.form['name']
    code = request.form.get('code') or None
    department_id = request.form.get('department_id') or None
    credits = request.form.get('credits') or None
    academic_hours = request.form.get('academic_hours') or None
    description = request.form.get('description') or None

    query = "INSERT INTO subject (name, code, department_id, credits, academic_hours, description) VALUES (%s, %s, %s, %s, %s, %s)"

    if db.execute_query(query, (name, code, department_id, credits, academic_hours, description)):
        flash('✅ Пән сәтті қосылды', 'success')
    else:
        flash('❌ Пәнді қосу кезінде қате орын алды', 'error')
    return redirect(url_for('subjects'))


@app.route('/edit_subject/<int:id>', methods=['GET', 'POST'])
def edit_subject(id):
    if request.method == 'POST':
        name = request.form['name']
        code = request.form.get('code') or None
        department_id = request.form.get('department_id') or None
        credits = request.form.get('credits') or None
        academic_hours = request.form.get('academic_hours') or None
        description = request.form.get('description') or None

        query = """
            UPDATE subject 
            SET name=%s, code=%s, department_id=%s, credits=%s, academic_hours=%s, description=%s
            WHERE id=%s
        """

        if db.execute_query(query, (name, code, department_id, credits, academic_hours, description, id)):
            flash('✅ Пән сәтті жаңартылды', 'success')
            return redirect(url_for('subjects'))
        else:
            flash('❌ Пәнді жаңарту кезінде қате орын алды', 'error')

    subject = db.execute_query("SELECT * FROM subject WHERE id = %s", (id,), fetch=True)
    if not subject:
        flash('❌ Пән табылмады', 'error')
        return redirect(url_for('subjects'))

    subject = subject[0]
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('edit_subject.html', subject=subject, departments=departments)


@app.route('/delete_subject/<int:id>')
def delete_subject(id):
    if db.execute_query("DELETE FROM subject WHERE id = %s", (id,)):
        flash('✅ Пән сәтті жойылды', 'success')
    else:
        flash('❌ Пәнді жою кезінде қате орын алды', 'error')
    return redirect(url_for('subjects'))


# ========== ОҚЫТУШЫЛАР ==========

@app.route('/teachers')
def teachers():
    query = """
        SELECT t.*, d.name as department_name 
        FROM teacher t 
        LEFT JOIN department d ON t.department_id = d.id 
        ORDER BY t.fullname
    """
    teachers_data = db.execute_query(query, fetch=True)

    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('teachers.html', teachers=teachers_data, departments=departments)


@app.route('/add_teacher', methods=['POST'])
def add_teacher():
    fullname = request.form['fullname']
    email = request.form.get('email') or None
    phone = request.form.get('phone') or None
    department_id = request.form.get('department_id') or None
    academic_degree = request.form.get('academic_degree') or None
    position = request.form.get('position') or None

    query = "INSERT INTO teacher (fullname, email, phone, department_id, academic_degree, position) VALUES (%s, %s, %s, %s, %s, %s)"

    if db.execute_query(query, (fullname, email, phone, department_id, academic_degree, position)):
        flash('✅ Оқытушы сәтті қосылды', 'success')
    else:
        flash('❌ Оқытушыны қосу кезінде қате орын алды', 'error')
    return redirect(url_for('teachers'))


@app.route('/edit_teacher/<int:id>', methods=['GET', 'POST'])
def edit_teacher(id):
    if request.method == 'POST':
        fullname = request.form['fullname']
        email = request.form.get('email') or None
        phone = request.form.get('phone') or None
        department_id = request.form.get('department_id') or None
        academic_degree = request.form.get('academic_degree') or None
        position = request.form.get('position') or None

        query = """
            UPDATE teacher 
            SET fullname=%s, email=%s, phone=%s, department_id=%s, 
                academic_degree=%s, position=%s
            WHERE id=%s
        """

        if db.execute_query(query, (fullname, email, phone, department_id, academic_degree, position, id)):
            flash('✅ Оқытушы сәтті жаңартылды', 'success')
            return redirect(url_for('teachers'))
        else:
            flash('❌ Оқытушыны жаңарту кезінде қате орын алды', 'error')

    teacher = db.execute_query("SELECT * FROM teacher WHERE id = %s", (id,), fetch=True)
    if not teacher:
        flash('❌ Оқытушы табылмады', 'error')
        return redirect(url_for('teachers'))

    teacher = teacher[0]
    departments = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)

    return render_template('edit_teacher.html', teacher=teacher, departments=departments)


@app.route('/delete_teacher/<int:id>')
def delete_teacher(id):
    if db.execute_query("DELETE FROM teacher WHERE id = %s", (id,)):
        flash('✅ Оқытушы сәтті жойылды', 'success')
    else:
        flash('❌ Оқытушыны жою кезінде қате орын алды', 'error')
    return redirect(url_for('teachers'))


# ========== МАТЕРИАЛ ТҮРЛЕРІ ==========

@app.route('/types')
def material_types():
    types_data = db.execute_query("SELECT * FROM material_type ORDER BY name", fetch=True)
    return render_template('types.html', types=types_data)


@app.route('/add_type', methods=['POST'])
def add_type():
    name = request.form['name']
    description = request.form.get('description') or None

    query = "INSERT INTO material_type (name, description) VALUES (%s, %s)"

    if db.execute_query(query, (name, description)):
        flash('✅ Материал түрі сәтті қосылды', 'success')
    else:
        flash('❌ Материал түрін қосу кезінде қате орын алды', 'error')
    return redirect(url_for('material_types'))


@app.route('/edit_type/<int:id>', methods=['GET', 'POST'])
def edit_type(id):
    if request.method == 'POST':
        name = request.form['name']
        description = request.form.get('description') or None

        query = """
            UPDATE material_type 
            SET name=%s, description=%s
            WHERE id=%s
        """

        if db.execute_query(query, (name, description, id)):
            flash('✅ Материал түрі сәтті жаңартылды', 'success')
            return redirect(url_for('material_types'))
        else:
            flash('❌ Материал түрін жаңарту кезінде қате орын алды', 'error')

    material_type = db.execute_query("SELECT * FROM material_type WHERE id = %s", (id,), fetch=True)
    if not material_type:
        flash('❌ Материал түрі табылмады', 'error')
        return redirect(url_for('material_types'))

    material_type = material_type[0]
    return render_template('edit_type.html', material_type=material_type)


@app.route('/delete_type/<int:id>')
def delete_type(id):
    if db.execute_query("DELETE FROM material_type WHERE id = %s", (id,)):
        flash('✅ Материал түрі сәтті жойылды', 'success')
    else:
        flash('❌ Материал түрін жою кезінде қате орын алды', 'error')
    return redirect(url_for('material_types'))


# ========== КАФЕДРАЛАР ==========

@app.route('/departments')
def departments():
    departments_data = db.execute_query("SELECT * FROM department ORDER BY name", fetch=True)
    return render_template('departments.html', departments=departments_data)


@app.route('/add_department', methods=['POST'])
def add_department():
    name = request.form['name']
    code = request.form.get('code') or None
    description = request.form.get('description') or None

    query = "INSERT INTO department (name, code, description) VALUES (%s, %s, %s)"

    if db.execute_query(query, (name, code, description)):
        flash('✅ Кафедра сәтті қосылды', 'success')
    else:
        flash('❌ Кафедраны қосу кезінде қате орын алды', 'error')
    return redirect(url_for('departments'))


@app.route('/edit_department/<int:id>', methods=['GET', 'POST'])
def edit_department(id):
    if request.method == 'POST':
        name = request.form['name']
        code = request.form.get('code') or None
        description = request.form.get('description') or None

        query = """
            UPDATE department 
            SET name=%s, code=%s, description=%s
            WHERE id=%s
        """

        if db.execute_query(query, (name, code, description, id)):
            flash('✅ Кафедра сәтті жаңартылды', 'success')
            return redirect(url_for('departments'))
        else:
            flash('❌ Кафедраны жаңарту кезінде қате орын алды', 'error')

    department = db.execute_query("SELECT * FROM department WHERE id = %s", (id,), fetch=True)
    if not department:
        flash('❌ Кафедра табылмады', 'error')
        return redirect(url_for('departments'))

    department = department[0]
    return render_template('edit_department.html', department=department)


@app.route('/delete_department/<int:id>')
def delete_department(id):
    if db.execute_query("DELETE FROM department WHERE id = %s", (id,)):
        flash('✅ Кафедра сәтті жойылды', 'success')
    else:
        flash('❌ Кафедраны жою кезінде қате орын алды', 'error')
    return redirect(url_for('departments'))


# API для статистики
@app.route('/api/stats')
def api_stats():
    stats = {
        'materials_count': db.execute_query("SELECT COUNT(*) FROM material", fetch=True)[0]['count'],
        'subjects_count': db.execute_query("SELECT COUNT(*) FROM subject", fetch=True)[0]['count'],
        'teachers_count': db.execute_query("SELECT COUNT(*) FROM teacher", fetch=True)[0]['count'],
        'types_count': db.execute_query("SELECT COUNT(*) FROM material_type", fetch=True)[0]['count'],
        'departments_count': db.execute_query("SELECT COUNT(*) FROM department", fetch=True)[0]['count']
    }
    return jsonify(stats)


# ========== ПОИСК ПО КАЖДОЙ ТАБЛИЦЕ ==========

@app.route('/search_materials', methods=['GET'])
def search_materials():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('materials'))

    search_results = db.execute_query("""
        SELECT m.*, s.name as subject_name, t.fullname as teacher_name,
               mt.name as type_name, d.name as department_name
        FROM material m
        LEFT JOIN subject s ON m.subject_id = s.id
        LEFT JOIN teacher t ON m.teacher_id = t.id
        LEFT JOIN material_type mt ON m.type_id = mt.id
        LEFT JOIN department d ON m.department_id = d.id
        WHERE m.title ILIKE %s OR m.description ILIKE %s
        ORDER BY m.created_at DESC
    """, [f'%{query}%', f'%{query}%'], fetch=True)

    return render_template('search_results.html',
                           results=search_results,
                           search_query=query,
                           search_type='materials')


@app.route('/search_teachers', methods=['GET'])
def search_teachers():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('teachers'))

    search_results = db.execute_query("""
        SELECT t.*, d.name as department_name
        FROM teacher t
        LEFT JOIN department d ON t.department_id = d.id
        WHERE t.fullname ILIKE %s OR t.email ILIKE %s OR t.position ILIKE %s
        ORDER BY t.fullname
    """, [f'%{query}%', f'%{query}%', f'%{query}%'], fetch=True)

    return render_template('search_results.html',
                           results=search_results,
                           search_query=query,
                           search_type='teachers')


@app.route('/search_subjects', methods=['GET'])
def search_subjects():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('subjects'))

    search_results = db.execute_query("""
        SELECT s.*, d.name as department_name
        FROM subject s
        LEFT JOIN department d ON s.department_id = d.id
        WHERE s.name ILIKE %s OR s.code ILIKE %s OR s.description ILIKE %s
        ORDER BY s.name
    """, [f'%{query}%', f'%{query}%', f'%{query}%'], fetch=True)

    return render_template('search_results.html',
                           results=search_results,
                           search_query=query,
                           search_type='subjects')


@app.route('/search_departments', methods=['GET'])
def search_departments():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('departments'))

    search_results = db.execute_query("""
        SELECT *
        FROM department
        WHERE name ILIKE %s OR code ILIKE %s OR description ILIKE %s
        ORDER BY name
    """, [f'%{query}%', f'%{query}%', f'%{query}%'], fetch=True)

    return render_template('search_results.html',
                           results=search_results,
                           search_query=query,  # Исправлено
                           search_type='departments')

@app.route('/search_types', methods=['GET'])
def search_types():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('material_types'))

    search_results = db.execute_query("""
        SELECT *
        FROM material_type
        WHERE name ILIKE %s OR description ILIKE %s
        ORDER BY name
    """, [f'%{query}%', f'%{query}%'], fetch=True)

    return render_template('search_results.html',
                           results=search_results,
                           search_query=query,  # Исправлено: search_query вместо search_query
                           search_type='types')


if __name__ == '__main__':
    db.init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)