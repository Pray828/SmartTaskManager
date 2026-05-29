from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import Config
from models import db, Task
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    tasks = Task.query.order_by(Task.completed.asc(), Task.due_date.asc(), Task.priority.desc()).all()
    stats = {
        'total': len(tasks),
        'pending': len([t for t in tasks if not t.completed]),
        'completed': len([t for t in tasks if t.completed]),
        'high_priority': len([t for t in tasks if t.priority == 'High' and not t.completed])
    }
    return render_template('index.html', tasks=tasks, stats=stats)

@app.route('/add', methods=['POST'])
def add_task():
    title = request.form.get('title')
    description = request.form.get('description')
    priority = request.form.get('priority', 'Medium')
    category = request.form.get('category', 'General')
    due_date_str = request.form.get('due_date')
    
    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
        except ValueError:
            pass

    if title:
        new_task = Task(
            title=title,
            description=description,
            priority=priority,
            category=category,
            due_date=due_date
        )
        db.session.add(new_task)
        db.session.commit()
        flash('Task added successfully!', 'success')
    else:
        flash('Title is required!', 'danger')
        
    return redirect(url_for('index'))

@app.route('/toggle/<int:task_id>')
def toggle_task(task_id):
    task = Task.query.get_or_404(task_id)
    task.completed = not task.completed
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted!', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
