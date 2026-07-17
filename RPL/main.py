"""
Aplikasi Pemesanan Menu Cafe Berbasis Web
Dibuat dengan Python Flask + SQLite
"""
#========perubahan Mamen
#from flask import Flask, render_template, request, redirect
#from flask import url_for, session, flash

#di ubah Mamen
from flask import Flask, render_template, request, redirect, abort
from flask import url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'cafe_secret_key_2026'
DATABASE = 'cafe.db'


# ============================================================
# DATABASE SETUP
# ============================================================
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # Tabel User
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'pelanggan'
    )''')

    # Tabel Menu
    c.execute('''CREATE TABLE IF NOT EXISTS menu (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        kategori TEXT NOT NULL,
        harga INTEGER NOT NULL,
        deskripsi TEXT,
        gambar TEXT,
        stok INTEGER DEFAULT 50
    )''')

    # Tabel Pesanan
    c.execute('''CREATE TABLE IF NOT EXISTS pesanan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        nama_pelanggan TEXT NOT NULL,
        no_meja TEXT NOT NULL,
        total INTEGER NOT NULL,
        status TEXT DEFAULT 'Menunggu',
        tanggal TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # Tabel Detail Pesanan
    c.execute('''CREATE TABLE IF NOT EXISTS detail_pesanan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pesanan_id INTEGER NOT NULL,
        menu_id INTEGER NOT NULL,
        jumlah INTEGER NOT NULL,
        subtotal INTEGER NOT NULL,
        FOREIGN KEY (pesanan_id) REFERENCES pesanan(id),
        FOREIGN KEY (menu_id) REFERENCES menu(id)
    )''')

    # Data default admin
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('admin', 'admin123', 'admin')
        )
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('user', 'user123', 'pelanggan')
        )

    # Data default menu
    c.execute("SELECT COUNT(*) as cnt FROM menu")
    if c.fetchone()['cnt'] == 0:
        menu_data = [
            ('Espresso', 'Kopi', 18000,
             'Kopi hitam pekat khas Italia', '☕', 50),
            ('Cappuccino', 'Kopi', 25000,
             'Espresso dengan susu steamed dan foam', '☕', 50),
            ('Latte', 'Kopi', 28000,
             'Espresso dengan susu lembut', '☕', 50),
            ('Americano', 'Kopi', 20000,
             'Espresso dengan air panas', '☕', 50),
            ('Matcha Latte', 'Non-Kopi', 30000,
             'Teh hijau matcha dengan susu', '🍵', 40),
            ('Chocolate', 'Non-Kopi', 26000,
             'Cokelat panas premium', '🍫', 40),
            ('Lemon Tea', 'Non-Kopi', 18000,
             'Teh segar dengan perasan lemon', '🍋', 50),
            ('Croissant', 'Makanan', 22000,
             'Pastry renyah khas Perancis', '🥐', 30),
            ('Sandwich', 'Makanan', 35000,
             'Roti isi daging dan sayuran segar', '🥪', 25),
            ('Pasta Carbonara', 'Makanan', 45000,
             'Pasta dengan saus krim dan bacon', '🍝', 20),
            ('Kentang Goreng', 'Makanan', 20000,
             'Kentang goreng renyah dengan saus', '🍟', 40),
            ('Tiramisu', 'Dessert', 32000,
             'Kue khas Italia dengan kopi dan mascarpone', '🍰', 20),
            ('Cheesecake', 'Dessert', 30000,
             'Kue keju lembut dengan topping berry', '🍰', 20),
            ('Brownies', 'Dessert', 25000,
             'Brownies cokelat hangat dengan ice cream', '🍫', 25),
        ]
        c.executemany(
            "INSERT INTO menu "
            "(nama, kategori, harga, deskripsi, gambar, stok) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            menu_data
        )

    conn.commit()
    conn.close()


# ============================================================
# ROUTES - AUTH
# ============================================================
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('menu'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Selamat datang, {user["username"]}!', 'success')
            return redirect(url_for('index'))
        flash('Username atau password salah!', 'danger')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password, role) "
                "VALUES (?, ?, ?)",
                (username, password, 'pelanggan')
            )
            conn.commit()
            flash('Pendaftaran berhasil! Silakan login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username sudah digunakan!', 'danger')
        finally:
            conn.close()
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('login'))


# ============================================================
# ROUTES - PELANGGAN
# ============================================================
@app.route('/menu')
def menu():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    kategori = request.args.get('kategori', 'Semua')
    search = request.args.get('search', '')

    query = "SELECT * FROM menu WHERE 1=1"
    params = []
    if kategori != 'Semua':
        query += " AND kategori=?"
        params.append(kategori)
    if search:
        query += " AND nama LIKE ?"
        params.append(f'%{search}%')

    menus = conn.execute(query, params).fetchall()
    kategoris = conn.execute(
        "SELECT DISTINCT kategori FROM menu"
    ).fetchall()
    conn.close()

    cart = session.get('cart', {})
    cart_count = sum(cart.values())
    return render_template(
        'menu.html',
        menus=menus,
        kategoris=kategoris,
        selected=kategori,
        search=search,
        cart_count=cart_count
    )


@app.route('/add_to_cart/<int:menu_id>')
def add_to_cart(menu_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cart = session.get('cart', {})
    cart[str(menu_id)] = cart.get(str(menu_id), 0) + 1
    session['cart'] = cart
    flash('Item ditambahkan ke keranjang!', 'success')
    return redirect(url_for('menu'))


@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cart = session.get('cart', {})
    items = []
    total = 0
    if cart:
        conn = get_db()
        for menu_id, jumlah in cart.items():
            m = conn.execute(
                "SELECT * FROM menu WHERE id=?", (menu_id,)
            ).fetchone()
            if m:
                subtotal = m['harga'] * jumlah
                items.append({
                    'menu': m,
                    'jumlah': jumlah,
                    'subtotal': subtotal
                })
                total += subtotal
        conn.close()
    return render_template('cart.html', items=items, total=total)


@app.route('/update_cart/<int:menu_id>/<action>')
def update_cart(menu_id, action):
    cart = session.get('cart', {})
    key = str(menu_id)
    if action == 'plus':
        cart[key] = cart.get(key, 0) + 1
    elif action == 'minus':
        if key in cart:
            cart[key] -= 1
            if cart[key] <= 0:
                del cart[key]
    elif action == 'remove':
        cart.pop(key, None)
    session['cart'] = cart
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cart = session.get('cart', {})
    if not cart:
        flash('Keranjang kosong!', 'warning')
        return redirect(url_for('menu'))

    if request.method == 'POST':
        nama = request.form['nama']
        no_meja = request.form['no_meja']

        conn = get_db()
        total = 0
        details = []
        for menu_id, jumlah in cart.items():
            m = conn.execute(
                "SELECT * FROM menu WHERE id=?", (menu_id,)
            ).fetchone()
            if m:
                subtotal = m['harga'] * jumlah
                total += subtotal
                details.append((m['id'], jumlah, subtotal))

        tanggal = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur = conn.execute(
            "INSERT INTO pesanan "
            "(user_id, nama_pelanggan, no_meja, total, tanggal) "
            "VALUES (?, ?, ?, ?, ?)",
            (session['user_id'], nama, no_meja, total, tanggal)
        )
        pesanan_id = cur.lastrowid

        for menu_id, jumlah, subtotal in details:
            conn.execute(
                "INSERT INTO detail_pesanan "
                "(pesanan_id, menu_id, jumlah, subtotal) "
                "VALUES (?, ?, ?, ?)",
                (pesanan_id, menu_id, jumlah, subtotal)
            )
        conn.commit()
        conn.close()

        session['cart'] = {}
        flash(f'Pesanan #{pesanan_id} berhasil dibuat!', 'success')
        return redirect(url_for('pesanan_detail', pesanan_id=pesanan_id))

    # GET - tampilkan form checkout
    items = []
    total = 0
    conn = get_db()
    for menu_id, jumlah in cart.items():
        m = conn.execute(
            "SELECT * FROM menu WHERE id=?", (menu_id,)
        ).fetchone()
        if m:
            subtotal = m['harga'] * jumlah
            items.append({
                'menu': m,
                'jumlah': jumlah,
                'subtotal': subtotal
            })
            total += subtotal
    conn.close()
    return render_template('checkout.html', items=items, total=total)



## perubahan Mamen
# @app.route('/pesanan/<int:pesanan_id>')
# def pesanan_detail(pesanan_id):
#     if 'user_id' not in session:
#         return redirect(url_for('login'))
#
#     conn = get_db()
#     pesanan = conn.execute(
#         "SELECT * FROM pesanan WHERE id=?", (pesanan_id,)
#     ).fetchone()
#
#     details = conn.execute(
#         '''SELECT d.*, m.nama, m.harga, m.gambar
#            FROM detail_pesanan d
#            JOIN menu m ON d.menu_id = m.id
#            WHERE d.pesanan_id=?''',
#         (pesanan_id,)
#     ).fetchall()
#
#     conn.close()
#     return render_template(
#         'pesanan_detail.html',
#         pesanan=pesanan,
#         details=details
#     )


# ============================================================
# ROUTE DETAIL PESANAN - KODE BARU
# Pelanggan hanya bisa melihat pesanannya sendiri.
# Admin tetap bisa melihat semua pesanan.
# ============================================================

@app.route('/pesanan/<int:pesanan_id>')
def pesanan_detail(pesanan_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db()
    pesanan = conn.execute(
        "SELECT * FROM pesanan WHERE id=?", (pesanan_id,)
    ).fetchone()

    if pesanan is None:
        conn.close()
        abort(404)

    if session.get('role') != 'admin' and pesanan['user_id'] != session['user_id']:
        conn.close()
        abort(403)

    details = conn.execute(
        '''SELECT d.*, m.nama, m.harga, m.gambar
           FROM detail_pesanan d
           JOIN menu m ON d.menu_id = m.id
           WHERE d.pesanan_id=?''',
        (pesanan_id,)
    ).fetchall()

    conn.close()
    return render_template(
        'pesanan_detail.html',
        pesanan=pesanan,
        details=details
    )


@app.route('/riwayat')
def riwayat():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    if session.get('role') == 'admin':
        pesanans = conn.execute(
            "SELECT * FROM pesanan ORDER BY id DESC"
        ).fetchall()
    else:
        pesanans = conn.execute(
            "SELECT * FROM pesanan WHERE user_id=? ORDER BY id DESC",
            (session['user_id'],)
        ).fetchall()
    conn.close()
    return render_template('riwayat.html', pesanans=pesanans)


# ============================================================
# ROUTES - ADMIN
# ============================================================
@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    total_menu = conn.execute(
        "SELECT COUNT(*) as c FROM menu"
    ).fetchone()['c']
    total_pesanan = conn.execute(
        "SELECT COUNT(*) as c FROM pesanan"
    ).fetchone()['c']
    pesanan_baru = conn.execute(
        "SELECT COUNT(*) as c FROM pesanan WHERE status='Menunggu'"
    ).fetchone()['c']
    pendapatan = conn.execute(
        "SELECT SUM(total) as t FROM pesanan WHERE status='Selesai'"
    ).fetchone()['t'] or 0
    pesanan_terbaru = conn.execute(
        "SELECT * FROM pesanan ORDER BY id DESC LIMIT 5"
    ).fetchall()
    conn.close()
    return render_template(
        'admin_dashboard.html',
        total_menu=total_menu,
        total_pesanan=total_pesanan,
        pesanan_baru=pesanan_baru,
        pendapatan=pendapatan,
        pesanan_terbaru=pesanan_terbaru
    )


@app.route('/admin/menu')
def admin_menu():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    menus = conn.execute(
        "SELECT * FROM menu ORDER BY kategori, nama"
    ).fetchall()
    conn.close()
    return render_template('admin_menu.html', menus=menus)


@app.route('/admin/menu/tambah', methods=['GET', 'POST'])
def admin_menu_tambah():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    if request.method == 'POST':
        conn = get_db()
        conn.execute(
            "INSERT INTO menu "
            "(nama, kategori, harga, deskripsi, gambar, stok) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                request.form['nama'],
                request.form['kategori'],
                int(request.form['harga']),
                request.form['deskripsi'],
                request.form['gambar'] or '🍽️',
                int(request.form['stok'])
            )
        )
        conn.commit()
        conn.close()
        flash('Menu berhasil ditambahkan!', 'success')
        return redirect(url_for('admin_menu'))
    return render_template('admin_menu_form.html', menu=None)


@app.route('/admin/menu/edit/<int:menu_id>', methods=['GET', 'POST'])
def admin_menu_edit(menu_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    if request.method == 'POST':
        conn.execute(
            "UPDATE menu SET "
            "nama=?, kategori=?, harga=?, "
            "deskripsi=?, gambar=?, stok=? "
            "WHERE id=?",
            (
                request.form['nama'],
                request.form['kategori'],
                int(request.form['harga']),
                request.form['deskripsi'],
                request.form['gambar'] or '🍽️',
                int(request.form['stok']),
                menu_id
            )
        )
        conn.commit()
        conn.close()
        flash('Menu berhasil diupdate!', 'success')
        return redirect(url_for('admin_menu'))
    menu = conn.execute(
        "SELECT * FROM menu WHERE id=?", (menu_id,)
    ).fetchone()
    conn.close()
    return render_template('admin_menu_form.html', menu=menu)


@app.route('/admin/menu/hapus/<int:menu_id>')
def admin_menu_hapus(menu_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute("DELETE FROM menu WHERE id=?", (menu_id,))
    conn.commit()
    conn.close()
    flash('Menu berhasil dihapus!', 'success')
    return redirect(url_for('admin_menu'))


@app.route('/admin/pesanan/status/<int:pesanan_id>/<status>')
def admin_pesanan_status(pesanan_id, status):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute(
        "UPDATE pesanan SET status=? WHERE id=?",
        (status, pesanan_id)
    )
    conn.commit()
    conn.close()
    flash(f'Status pesanan #{pesanan_id} diubah ke {status}', 'success')
    return redirect(url_for('riwayat'))


# ============================================================
# RUN APP
# ============================================================
if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("🌟 APLIKASI CAFE - SIAP DIGUNAKAN 🌟")
    print("=" * 60)
    print("URL       : http://localhost:5000")
    print("Admin     : username=admin, password=admin123")
    print("Pelanggan : username=user , password=user123")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)


# End of file

