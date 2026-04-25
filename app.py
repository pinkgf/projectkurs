from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from datetime import datetime
import re

# ========== НАСТРОЙКА ПРИЛОЖЕНИЯ ==========
app = Flask(__name__)
app.config['SECRET_KEY'] = 'modern_secret_key_2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите для доступа'

# ========== МОДЕЛИ БАЗЫ ДАННЫХ ==========

class User(UserMixin, db.Model):
    """Модель пользователя"""
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Category(db.Model):
    """Модель категории услуг"""
    __tablename__ = 'category'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    icon = db.Column(db.String(50), default='🏠')
    order = db.Column(db.Integer, default=0)
    subservices = db.relationship('SubService', backref='category', lazy=True, cascade='all, delete-orphan')

class SubService(db.Model):
    """Модель подуслуги"""
    __tablename__ = 'sub_service'
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    full_description = db.Column(db.Text, default='')
    price = db.Column(db.String(100))
    price_per = db.Column(db.String(50), default='м²')
    icon = db.Column(db.String(50), default='🔨')
    benefits = db.Column(db.Text, default='')

class Project(db.Model):
    """Модель проекта"""
    __tablename__ = 'project'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    year = db.Column(db.String(10))
    location = db.Column(db.String(200))
    area = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Message(db.Model):
    """Модель сообщения из формы контактов"""
    __tablename__ = 'message'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

class Review(db.Model):
    """Модель отзыва"""
    __tablename__ = 'review'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='reviews')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ========== ПУБЛИЧНЫЕ МАРШРУТЫ ==========

@app.route('/')
def index():
    categories = Category.query.order_by(Category.order).limit(6).all()
    projects = Project.query.order_by(Project.created_at.desc()).limit(6).all()
    reviews = Review.query.order_by(Review.created_at.desc()).limit(4).all()
    return render_template('index.html', categories=categories, projects=projects, reviews=reviews)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/services')
def services():
    categories = Category.query.order_by(Category.order).all()
    return render_template('services.html', categories=categories)

@app.route('/category/<int:id>')
def category_detail(id):
    category = Category.query.get_or_404(id)
    subservices = SubService.query.filter_by(category_id=id).all()
    other_categories = Category.query.filter(Category.id != id).limit(4).all()
    return render_template('category_detail.html', category=category, subservices=subservices, other_categories=other_categories)

@app.route('/subservice/<int:id>')
def subservice_detail(id):
    subservice = SubService.query.get_or_404(id)
    benefits_list = [b.strip() for b in subservice.benefits.split('\n') if b.strip()]
    related = SubService.query.filter(SubService.category_id == subservice.category_id, SubService.id != id).limit(4).all()
    return render_template('subservice_detail.html', subservice=subservice, benefits=benefits_list, related=related)

@app.route('/projects')
def projects():
    all_projects = Project.query.order_by(Project.created_at.desc()).all()
    return render_template('projects.html', projects=all_projects)

@app.route('/project/<int:id>')
def project_detail(id):
    project = Project.query.get_or_404(id)
    other_projects = Project.query.filter(Project.id != id).limit(3).all()
    return render_template('project_detail.html', project=project, other_projects=other_projects)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        msg = Message(
            name=request.form['name'],
            email=request.form['email'],
            phone=request.form.get('phone', ''),
            text=request.form['message']
        )
        db.session.add(msg)
        db.session.commit()
        flash('Сообщение отправлено! Мы свяжемся с вами.', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm_password']
        
        if len(username) < 3:
            flash('Имя слишком короткое', 'danger')
        elif User.query.filter_by(username=username).first():
            flash('Пользователь уже существует', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email уже используется', 'danger')
        elif password != confirm:
            flash('Пароли не совпадают', 'danger')
        elif len(password) < 6:
            flash('Пароль должен быть минимум 6 символов', 'danger')
        else:
            hashed = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(username=username, email=email, password=hashed)
            db.session.add(user)
            db.session.commit()
            flash('Регистрация успешна!', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and bcrypt.check_password_hash(user.password, request.form['password']):
            login_user(user)
            flash(f'Добро пожаловать, {user.username}!', 'success')
            return redirect(url_for('index'))
        flash('Неверные данные', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли', 'info')
    return redirect(url_for('index'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=current_user)

@app.route('/add_review', methods=['POST'])
@login_required
def add_review():
    review = Review(user_id=current_user.id, text=request.form['text'], rating=int(request.form.get('rating', 5)))
    db.session.add(review)
    db.session.commit()
    flash('Спасибо за отзыв!', 'success')
    return redirect(url_for('index'))

# ========== АДМИН-ПАНЕЛЬ ==========

@app.route('/admin')
@login_required
def admin():
    if not current_user.is_admin:
        flash('Нет доступа', 'danger')
        return redirect(url_for('index'))
    
    categories = Category.query.all()
    subservices = SubService.query.all()
    projects = Project.query.all()
    messages = Message.query.order_by(Message.created_at.desc()).all()
    
    return render_template('admin.html', 
                         categories=categories,
                         subservices=subservices,
                         projects=projects,
                         messages=messages)

# ----- Управление категориями -----
@app.route('/admin/categories')
@login_required
def admin_categories():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    categories = Category.query.order_by(Category.order).all()
    return render_template('admin_categories.html', categories=categories)

@app.route('/admin/category/add', methods=['GET', 'POST'])
@login_required
def admin_category_add():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    if request.method == 'POST':
        cat = Category(
            name=request.form['name'],
            description=request.form.get('description', ''),
            icon=request.form.get('icon', '🏠'),
            order=int(request.form.get('order', 0))
        )
        db.session.add(cat)
        db.session.commit()
        flash('Категория добавлена', 'success')
        return redirect(url_for('admin_categories'))
    return render_template('admin_category_form.html')

@app.route('/admin/category/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_category_edit(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    cat = Category.query.get_or_404(id)
    if request.method == 'POST':
        cat.name = request.form['name']
        cat.description = request.form.get('description', '')
        cat.icon = request.form.get('icon', '🏠')
        cat.order = int(request.form.get('order', 0))
        db.session.commit()
        flash('Категория обновлена', 'success')
        return redirect(url_for('admin_categories'))
    return render_template('admin_category_form.html', category=cat)

@app.route('/admin/category/delete/<int:id>')
@login_required
def admin_category_delete(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    cat = Category.query.get_or_404(id)
    db.session.delete(cat)
    db.session.commit()
    flash('Категория удалена', 'success')
    return redirect(url_for('admin_categories'))

# ----- Управление подуслугами -----
@app.route('/admin/subservices')
@login_required
def admin_subservices():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    subservices = SubService.query.all()
    categories = Category.query.all()
    return render_template('admin_subservices.html', subservices=subservices, categories=categories)

@app.route('/admin/subservice/add', methods=['GET', 'POST'])
@login_required
def admin_subservice_add():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    if request.method == 'POST':
        sub = SubService(
            name=request.form['name'],
            description=request.form['description'],
            full_description=request.form.get('full_description', ''),
            price=request.form['price'],
            price_per=request.form.get('price_per', 'м²'),
            icon=request.form.get('icon', '🔨'),
            benefits=request.form.get('benefits', ''),
            category_id=int(request.form['category_id'])
        )
        db.session.add(sub)
        db.session.commit()
        flash('Подуслуга добавлена', 'success')
        return redirect(url_for('admin_subservices'))
    return render_template('admin_subservice_form.html', categories=Category.query.all())

@app.route('/admin/subservice/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_subservice_edit(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    sub = SubService.query.get_or_404(id)
    if request.method == 'POST':
        sub.name = request.form['name']
        sub.description = request.form['description']
        sub.full_description = request.form.get('full_description', '')
        sub.price = request.form['price']
        sub.price_per = request.form.get('price_per', 'м²')
        sub.icon = request.form.get('icon', '🔨')
        sub.benefits = request.form.get('benefits', '')
        sub.category_id = int(request.form['category_id'])
        db.session.commit()
        flash('Подуслуга обновлена', 'success')
        return redirect(url_for('admin_subservices'))
    return render_template('admin_subservice_form.html', subservice=sub, categories=Category.query.all())

@app.route('/admin/subservice/delete/<int:id>')
@login_required
def admin_subservice_delete(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    sub = SubService.query.get_or_404(id)
    db.session.delete(sub)
    db.session.commit()
    flash('Подуслуга удалена', 'success')
    return redirect(url_for('admin_subservices'))

# ----- Управление проектами -----
@app.route('/admin/projects')
@login_required
def admin_projects():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    projects = Project.query.all()
    return render_template('admin_projects.html', projects=projects)

@app.route('/admin/project/add', methods=['GET', 'POST'])
@login_required
def admin_project_add():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    if request.method == 'POST':
        p = Project(
            title=request.form['title'],
            description=request.form['description'],
            year=request.form['year'],
            location=request.form.get('location', ''),
            area=request.form.get('area', '')
        )
        db.session.add(p)
        db.session.commit()
        flash('Проект добавлен', 'success')
        return redirect(url_for('admin_projects'))
    return render_template('admin_project_form.html')

@app.route('/admin/project/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_project_edit(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    p = Project.query.get_or_404(id)
    if request.method == 'POST':
        p.title = request.form['title']
        p.description = request.form['description']
        p.year = request.form['year']
        p.location = request.form.get('location', '')
        p.area = request.form.get('area', '')
        db.session.commit()
        flash('Проект обновлен', 'success')
        return redirect(url_for('admin_projects'))
    return render_template('admin_project_form.html', project=p)

@app.route('/admin/project/delete/<int:id>')
@login_required
def admin_project_delete(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    p = Project.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash('Проект удален', 'success')
    return redirect(url_for('admin_projects'))

# ----- Управление сообщениями -----
@app.route('/admin/messages')
@login_required
def admin_messages():
    if not current_user.is_admin:
        flash('Нет доступа', 'danger')
        return redirect(url_for('index'))
    messages = Message.query.order_by(Message.created_at.desc()).all()
    return render_template('admin_messages.html', messages=messages)

@app.route('/admin/message/read/<int:id>')
@login_required
def admin_message_read(id):
    if not current_user.is_admin:
        flash('Нет доступа', 'danger')
        return redirect(url_for('index'))
    msg = Message.query.get_or_404(id)
    msg.is_read = True
    db.session.commit()
    flash('Сообщение отмечено как прочитанное', 'success')
    return redirect(url_for('admin_messages'))

@app.route('/admin/message/delete/<int:id>')
@login_required
def admin_message_delete(id):
    if not current_user.is_admin:
        flash('Нет доступа', 'danger')
        return redirect(url_for('index'))
    msg = Message.query.get_or_404(id)
    db.session.delete(msg)
    db.session.commit()
    flash('Сообщение удалено', 'success')
    return redirect(url_for('admin_messages'))

# ========== ЗАПУСК ПРИЛОЖЕНИЯ ==========
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Создание администратора при первом запуске
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@stroymaster.ru',
                password=bcrypt.generate_password_hash('admin123').decode('utf-8'),
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
            print('=' * 50)
            print('✅ Админ создан: admin / admin123')
            print('=' * 50)
        
        # Добавление тестовых категорий если их нет
        if Category.query.count() == 0:
            categories = [
                Category(name='Строительство домов', description='Строим дома любой сложности', icon='🏗️', order=1),
                Category(name='Ремонт и отделка', description='Косметический и капитальный ремонт', icon='🔨', order=2),
                Category(name='Проектирование', description='Архитектурные решения', icon='📐', order=3),
            ]
            for cat in categories:
                db.session.add(cat)
            db.session.commit()
            print('✅ Добавлены тестовые категории')
    
    app.run(host='0.0.0.0', port=5000, debug=True)
