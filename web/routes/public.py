from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from flask_login import login_required, login_user, logout_user, current_user
from web.database import db
from web.models import Product, Customer, User, Sale, SaleItem
from web.utils import generate_qr_code

bp = Blueprint('public', __name__, url_prefix='')

@bp.route('/')
def index():
    products = Product.query.filter(Product.stock > 0).all()
    return render_template('public/index.html', products=products)

@bp.route('/product/<int:id>')
def product_detail(id):
    product = Product.query.get_or_404(id)
    return render_template('public/product.html', product=product)

@bp.route('/cart')
def cart():
    cart_items = session.get('cart', {})
    items = []
    total = 0
    for product_id, quantity in cart_items.items():
        product = Product.query.get(int(product_id))
        if product:
            item_total = product.price * quantity
            total += item_total
            items.append({
                'product': product,
                'quantity': quantity,
                'total': item_total
            })
    return render_template('public/cart.html', items=items, total=total)

@bp.route('/cart/add/<int:id>')
def add_to_cart(id):
    product = Product.query.get_or_404(id)
    if product.stock <= 0:
        flash('Товар временно недоступен', 'danger')
        return redirect(url_for('public.product_detail', id=id))
    
    cart = session.get('cart', {})
    str_id = str(id)
    cart[str_id] = cart.get(str_id, 0) + 1
    session['cart'] = cart
    flash(f'Товар "{product.name}" добавлен в корзину', 'success')
    return redirect(request.referrer or url_for('public.index'))

@bp.route('/cart/remove/<int:id>')
def remove_from_cart(id):
    cart = session.get('cart', {})
    str_id = str(id)
    if str_id in cart:
        del cart[str_id]
        session['cart'] = cart
        flash('Товар удалён из корзины', 'info')
    return redirect(url_for('public.cart'))

@bp.route('/cart/update', methods=['POST'])
def update_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    cart = session.get('cart', {})
    if quantity <= 0:
        cart.pop(product_id, None)
    else:
        cart[product_id] = quantity
    session['cart'] = cart
    return redirect(url_for('public.cart'))

@bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    customer = Customer.query.filter_by(user_id=current_user.id).first()
    if not customer:
        customer = Customer(
            name=current_user.full_name or current_user.username,
            email=current_user.email,
            user_id=current_user.id
        )
        db.session.add(customer)
        db.session.commit()

    if request.method == 'POST':
        cart = session.get('cart', {})
        if not cart:
            flash('Корзина пуста', 'danger')
            return redirect(url_for('public.index'))
        
        items = []
        total = 0.0
        for product_id, quantity in cart.items():
            product = Product.query.get(int(product_id))
            if not product or product.stock < quantity:
                flash(f'Товара "{product.name}" недостаточно на складе', 'danger')
                return redirect(url_for('public.cart'))
            item_total = product.price * quantity
            total += item_total
            items.append((product, quantity, product.price))
        
        sale = Sale(
            customer_id=customer.id,
            user_id=current_user.id,
            total=total
        )
        db.session.add(sale)
        db.session.commit()
        
        for product, quantity, price in items:
            item = SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                quantity=quantity,
                price=price,
                discount=0
            )
            db.session.add(item)
            product.stock -= quantity
        
        earned_points = int(total / current_app.config.get('BONUS_RATE', 100))
        customer.bonus_points += earned_points
        customer.total_spent += total
        db.session.commit()
        
        session.pop('cart', None)
        flash(f'Заказ #{sale.id} оформлен! Начислено {earned_points} бонусов.', 'success')
        return redirect(url_for('public.orders'))
    
    cart = session.get('cart', {})
    items = []
    total = 0
    for product_id, quantity in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            item_total = product.price * quantity
            total += item_total
            items.append({
                'product': product,
                'quantity': quantity,
                'total': item_total
            })
    return render_template('public/checkout.html', items=items, total=total, customer=customer)

@bp.route('/orders')
@login_required
def orders():
    customer = Customer.query.filter_by(user_id=current_user.id).first()
    if not customer:
        flash('У вас нет профиля покупателя', 'info')
        return redirect(url_for('public.index'))
    sales = Sale.query.filter_by(customer_id=customer.id).order_by(Sale.date.desc()).all()
    return render_template('public/orders.html', sales=sales)

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    customer = Customer.query.filter_by(user_id=current_user.id).first()
    if not customer:
        customer = Customer(
            name=current_user.full_name or current_user.username,
            email=current_user.email,
            user_id=current_user.id
        )
        db.session.add(customer)
        db.session.commit()
    
    if request.method == 'POST':
        customer.name = request.form.get('name')
        customer.phone = request.form.get('phone')
        customer.email = request.form.get('email')
        customer.address = request.form.get('address')
        
        current_user.full_name = request.form.get('name')
        current_user.email = request.form.get('email')
        db.session.commit()
        
        flash('Профиль обновлён', 'success')
        return redirect(url_for('public.profile'))
    
    return render_template('public/profile.html', customer=customer)

@bp.route('/order/<int:id>')
@login_required
def order_detail(id):
    sale = Sale.query.get_or_404(id)
    customer = Customer.query.filter_by(user_id=current_user.id).first()
    if not customer or sale.customer_id != customer.id:
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('public.orders'))
    
    qr_code = generate_qr_code(url_for('public.order_detail', id=sale.id, _external=True))
    return render_template('public/order_detail.html', sale=sale, qr_code=qr_code)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('public.index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if User.query.filter_by(username=username).first():
            flash('Имя пользователя занято', 'danger')
            return redirect(url_for('public.register'))
        if User.query.filter_by(email=email).first():
            flash('Email уже зарегистрирован', 'danger')
            return redirect(url_for('public.register'))
        
        user = User(username=username, role='customer', full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        customer = Customer(
            name=full_name or username,
            phone=phone,
            email=email,
            address=address,
            user_id=user.id
        )
        db.session.add(customer)
        db.session.commit()
        
        login_user(user)
        flash('Регистрация прошла успешно!', 'success')
        return redirect(url_for('public.index'))
    return render_template('public/register.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('public.index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('public.index'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')
    return render_template('public/login.html')

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('public.index'))