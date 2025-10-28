from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'claveSecreta'

def get_db_connection():
    conn = sqlite3.connect('tareas.db')
    conn.row_factory = sqlite3.Row
    return conn

# ------------------ AUTENTICACIÓN ------------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        existing = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if existing:
            conn.close()
            flash('El usuario ya existe', 'danger')
            return redirect(url_for('register'))
        password_hash = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)',
                     (username, password_hash, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        flash('Usuario registrado exitosamente', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('tareas'))
        flash('Credenciales incorrectas', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada', 'info')
    return redirect(url_for('login'))

# ------------------ TAREAS ------------------

@app.route('/')
def tareas():
    conn = get_db_connection()
    tareas = conn.execute('SELECT t.*, u.username FROM tasks t JOIN users u ON t.user_id = u.id').fetchall()
    conn.close()
    return render_template('tareas.html', tareas=tareas)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    tareas = conn.execute('SELECT * FROM tasks WHERE user_id = ?', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('dashboard.html', tareas=tareas)

@app.route('/task/new', methods=['POST'])
def nueva_tarea():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    title = request.form['title']
    description = request.form['description']
    conn = get_db_connection()
    conn.execute('INSERT INTO tasks (title, description, completed, user_id, created_at) VALUES (?, ?, ?, ?, ?)',
                 (title, description, 0, session['user_id'], datetime.now().isoformat()))
    conn.commit()
    conn.close()
    flash('Tarea creada', 'success')
    return redirect(url_for('dashboard'))

@app.route('/task/complete/<int:id>')
def completar_tarea(id):
    conn = get_db_connection()
    conn.execute('UPDATE tasks SET completed = 1 WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Tarea marcada como completada', 'info')
    return redirect(url_for('dashboard'))

@app.route('/task/edit/<int:id>', methods=['GET', 'POST'])
def editar_tarea(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    tarea = conn.execute('SELECT * FROM tasks WHERE id = ? AND user_id = ?', (id, session['user_id'])).fetchone()

    if not tarea:
        conn.close()
        flash('Tarea no encontrada o no autorizada', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        completed = 1 if 'completed' in request.form else 0

        conn.execute('UPDATE tasks SET title = ?, description = ?, completed = ? WHERE id = ?',
                     (title, description, completed, id))
        conn.commit()
        conn.close()
        flash('Tarea actualizada', 'success')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('form_tarea.html', tarea=tarea)


@app.route('/task/delete/<int:id>')
def eliminar_tarea(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tasks WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Tarea eliminada', 'warning')
    return redirect(url_for('dashboard'))

# ------------------ EJECUCIÓN ------------------

if __name__ == '__main__':
    app.run(debug=True)
