from flask import Flask, render_template, request, redirect, url_for, flash
from flask_mail import Mail, Message
from config import Config
from models import db, Task
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)
mail = Mail(app)
db.init_app(app)

with app.app_context():
    db.create_all()

def reminder_tasks():
    today = datetime.utcnow().date()
    cutoff = today + timedelta(days=2)
    return Task.query.filter(Task.completed == False).filter(Task.due_date.isnot(None)).filter(Task.due_date >= datetime.combine(today, datetime.min.time())).filter(Task.due_date <= datetime.combine(cutoff, datetime.max.time())).order_by(Task.due_date.asc()).all()

@app.route('/')
def index():
    tasks = Task.query.order_by(Task.completed.asc(), Task.due_date.asc(), Task.priority.desc()).all()
    reminders = reminder_tasks()
    stats = {
        'total': len(tasks),
        'pending': len([t for t in tasks if not t.completed]),
        'completed': len([t for t in tasks if t.completed]),
        'high_priority': len([t for t in tasks if t.priority == 'High' and not t.completed])
    }
    return render_template('index.html', tasks=tasks, stats=stats, reminders=reminders)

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

@app.route('/send-reminders', methods=['POST'])
def send_reminders():
    reminders = reminder_tasks()
    recipient = app.config.get('REMINDER_EMAIL') or app.config.get('MAIL_USERNAME')

    if not reminders:
        flash('No upcoming reminders to send right now.', 'info')
        return redirect(url_for('index'))

    if not recipient:
        flash('Reminder email is not configured. Set REMINDER_EMAIL or MAIL_USERNAME.', 'warning')
        return redirect(url_for('index'))

    try:
        lines = ['Smart Task Manager reminders:', '']
        for task in reminders:
            due = task.due_date.strftime('%b %d, %Y') if task.due_date else 'No due date'
            lines.append(f'- {task.title} | Priority: {task.priority} | Due: {due}')

        msg = Message(
            subject='Smart Task Manager Reminder',
            recipients=[recipient],
            body='\n'.join(lines)
        )
        mail.send(msg)
        flash(f'Reminder email sent to {recipient}.', 'success')
    except Exception as exc:
        flash(f'Could not send reminders: {exc}', 'danger')

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
