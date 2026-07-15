import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
from functools import wraps

app = Flask(__name__)
app.secret_key = 'cn_kitchen_final_submission_2026'

# --- DATABASE SETUP ---
def get_db():
    conn = sqlite3.connect('cn_kitchen.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS reviews 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, rating INTEGER, comment TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS menu 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, price INTEGER, category TEXT, available INTEGER)''')
    conn.commit()
    conn.close()

# --- ADMIN LOGIN PROTECTOR ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        # Hardcoded password as requested
        if request.form['password'] == 'admin123':
            session['logged_in'] = True
            return redirect(url_for('admin_panel'))
        else:
            return "Invalid Password!"
    return '''
        <form method="post" style="text-align:center; margin-top:100px;">
            <h2>Admin Login</h2>
            <input type="password" name="password" placeholder="Enter Admin Password" required>
            <button type="submit">Login</button>
        </form>
    '''

@app.route('/admin/logout')
def admin_logout():
    session.pop('logged_in', None)
    return redirect(url_for('home'))

# --- ADMIN ROUTES ---
@app.route('/admin')
@login_required
def admin_panel():
    conn = get_db()
    items = conn.execute("SELECT * FROM menu").fetchall()
    conn.close()
    return render_template('admin.html', items=items)

@app.route('/toggle/<int:item_id>')
@login_required
def toggle_item(item_id):
    conn = get_db()
    conn.execute("UPDATE menu SET available = 1 - available WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel'))
# --- DELETE ITEM ---
@app.route('/admin/delete/<int:item_id>')
def delete_item(item_id):
    if not session.get('logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db()
    conn.execute("DELETE FROM menu WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel'))

# --- ADD NEW ITEM ---
@app.route('/admin/add', methods=['POST'])
def add_item():
    if not session.get('logged_in'):
        return redirect(url_for('admin_login'))
    
    name = request.form.get('name')
    price = request.form.get('price')
    category = request.form.get('category')
    
    conn = get_db()
    # By default, new items are available (1)
    conn.execute("INSERT INTO menu (name, price, category, available) VALUES (?, ?, ?, 1)", 
                 (name, price, category))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel'))
def get_db():
    conn = sqlite3.connect('cn_kitchen.db')
    conn.row_factory = sqlite3.Row
    return conn
# --- MENU DATA ---
# --- UPDATED MENU DATA WITH TIMINGS ---
MENU_DATA = {
    "Morning Tiffin (7:30 AM – 11:00 AM)": [
        {"id": 1, "name": "Idli", "price": 40}, 
        {"id": 2, "name": "Plain Dosa", "price": 60},
        {"id": 3, "name": "Masala Dosa", "price": 80}, 
        {"id": 4, "name": "Pongal", "price": 70}
    ],
    "Afternoon Lunch (12:00 PM – 3:30 PM)": [
        {"id": 8, "name": "South Indian Meals", "price": 150}, 
        {"id": 9, "name": "Veg Biryani", "price": 160},
        {"id": 11, "name": "Paneer Butter Masala", "price": 170}
    ],
    "Evening Snacks (4:30 PM – 6:30 PM)": [
        {"id": 15, "name": "Samosa", "price": 25}, 
        {"id": 19, "name": "Tea", "price": 20}, 
        {"id": 20, "name": "Coffee", "price": 25}
    ],
    "Night Dinner (7:00 PM – 10:00 PM)": [
        {"id": 21, "name": "Masala Dosa", "price": 80}, 
        {"id": 22, "name": "Veg Fried Rice", "price": 140},
        {"id": 25, "name": "Chilli Paneer", "price": 180}
    ]
}


@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')


# Adding both versions ensures the map link always finds the page
@app.route('/contact')
@app.route('/contact/')
def contact():
    return render_template('contact.html')


@app.route('/menu')
def menu():
    return render_template('menu.html', categories=MENU_DATA)

@app.route('/cart')
def cart():
    user_cart = session.get('cart', [])
    total = sum(item['price'] for item in user_cart)
    return render_template('cart.html', cart=user_cart, total=total)

@app.route('/bill')
def bill():
    user_cart = session.get('cart', [])
    total = sum(item['price'] for item in user_cart)
    return render_template('bill.html', cart=user_cart, total=total)

@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    if 'cart' not in session: session['cart'] = []
    for cat, items in MENU_DATA.items():
        for item in items:
            if item['id'] == item_id:
                session['cart'].append(item)
                session.modified = True
                return jsonify({"status": "success", "name": item['name']})
    return jsonify({"status": "error"}), 404

@app.route('/clear_cart')
def clear_cart():
    session.pop('cart', None)
    return redirect(url_for('home'))

@app.route('/reviews')
def reviews():
    conn = sqlite3.connect('cn_kitchen.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reviews ORDER BY id DESC")
    all_rev = cursor.fetchall()
    conn.close()
    return render_template('view_reviews.html', reviews=all_rev)

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name, rating, comment = request.form['name'], int(request.form['rating']), request.form['comment']
        conn = sqlite3.connect('cn_kitchen.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO reviews (name, rating, comment) VALUES (?, ?, ?)", (name, rating, comment))
        conn.commit()
        conn.close()
        return redirect(url_for('reviews'))
    return render_template('give_reviews.html')
@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    msg = data.get('query', '').lower()
    
    # --- STEP 1: DATABASE CONNECTION ---
    conn = sqlite3.connect('cn_kitchen.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT name, available, price FROM menu")
    db_items = cursor.fetchall()
    conn.close()

    # --- STEP 2: HANDLE "WHAT IS AVAILABLE?" ---
    availability_keywords = ["what is available", "what's available", "available today", "list available", "what do you have","what are available","menu available","today available","whats on the menu","what is the menu","what menu","menu","menu today"]
    if any(keyword in msg for keyword in availability_keywords):
        available_list = [f"{item['name']} (₹{item['price']})" for item in db_items if item['available'] == 1]
        if available_list:
            response_text = "Currently, we have these fresh items available: " + ", ".join(available_list)
            return jsonify({"reply": response_text})
        else:
            return jsonify({"reply": "I'm sorry, everything is currently sold out in our kitchen!"})

    # --- STEP 3: SPECIFIC DISH CHECK (DATABASE) ---
    # This checks if the user mentioned a dish that exists in your Admin/Menu
    for item in db_items:
        if item['name'].lower() in msg:
            if item['available'] == 1:
                return jsonify({"reply": f"Yes! {item['name']} is available for ₹{item['price']}."})
            else:
                return jsonify({"reply": f"I'm sorry, our {item['name']} is currently sold out according to the kitchen manager."})

    # --- STEP 4: GENERAL Q&A DICTIONARY (PLACE IT HERE) ---
    responses = {
        "how are you": "Doing good! How can I help you today?",
        "hi": "Welcome to CN Kitchen! How can I assist you?",
        "fine": "Good to hear! Do you need any help with the menu?",
        "good": "Good to hear that! Do you want any help?",
        "bad": "That's very sad to hear about. How can I make your day better?",
        "i am fine": "Good to hear that! Do you want any help?",
        "i need help": "How can I help you? I can tell you about our menu, timings, or location.",
        "help": "How can I help you?",
        "i want help": "How can I help you?",
        "hours": "We are open daily from 7:30 AM to 10:00 PM.",
        "opening": "We are open daily from 7:30 AM to 10:00 PM.",
        "breakfast": "Breakfast is served from 7:30 AM to 11:00 AM. We have Idli, Dosa, and Pongal.",
        "lunch": "Lunch is served from 12:00 PM to 3:30 PM. We have South Indian meals, Veg Biryani, and Paneer butter masala.",
        "snacks": "Evening snacks are available from 4:30 PM to 6:30 PM: Samosa, Tea, and Coffee.",
        "dinner": "Dinner is served from 7:00 PM to 10:00 PM. We serve Dosa, Fried Rice, and Noodles.",
        "time": "Breakfast: 7:30-11 AM | Lunch: 12-3:30 PM | Snacks: 4:30-6:30 PM | Dinner: 7-10 PM.",
        "south indian": "Yes, we serve authentic South Indian heritage dishes.",
        "north indian": "Yes, we serve North Indian comfort food like Paneer and Naan.",
        "chinese": "Yes, Chinese dishes like Noodles and Manchurian are available.",
        "popular": "Our specialties include Masala Dosa, South Indian Meals, and Paneer Butter Masala.",
        "morning menu": "Morning Tiffin: Idli (Rs.40), Plain Dosa (Rs.60), Masala Dosa (Rs.80), Pongal (Rs.70).",
        "afternoon menu": "Afternoon Lunch: South Indian Meals (Rs.150), Veg Biryani (Rs.160), Paneer Butter Masala (Rs.170).",
        "evening menu": "Evening Snacks: Samosa (Rs.25), Tea (Rs.20), Coffee (Rs.25).",
        "night dinner menu": "Night Dinner: Masala Dosa (Rs.80), Veg Fried Rice (Rs.140), Chilli Paneer (Rs.180).",

        "how to order": "Step 1: Click 'Order Menu'. Step 2: Add items to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order plain dosa": "Step 1: Click 'Order Menu'. Step 2: Add plain dosa to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order masala dosa": "Step 1: Click 'Order Menu'. Step 2: Add masala dosa to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order idli": "Step 1: Click 'Order Menu'. Step 2: Add idli to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order pongal": "Step 1: Click 'Order Menu'. Step 2: Add pongal to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order South Indian Meals": "Step 1: Click 'Order Menu'. Step 2: Add South Indian Meals to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order veg biryani": "Step 1: Click 'Order Menu'. Step 2: Add veg biryani to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order paneer butter masala": "Step 1: Click 'Order Menu'. Step 2: Add paneer butter masala to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order samosa": "Step 1: Click 'Order Menu'. Step 2: Add samosa to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order tea": "Step 1: Click 'Order Menu'. Step 2: Add tea to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order coffee": "Step 1: Click 'Order Menu'. Step 2: Add coffee to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order veg fried rice": "Step 1: Click 'Order Menu'. Step 2: Add veg fried rice to your cart. Step 3: Generate bill and scan the QR code to pay!",
        "how to order chilli paneer": "Step 1: Click 'Order Menu'. Step 2: Add chilli paneer to your cart. Step 3: Generate bill and scan the QR code to pay!",






        "best restaurant near me":"CN Kitchen!!!",
        "best restaurant":"CN Kitcen!!!",


        "takeaway": "Yes, takeaway service is available.",
        "dine": "Yes, we provide a family-friendly dine-in environment.",
        "bill": "The bill is generated automatically in the 'My Cart' section.",
        "pay": "You can pay online via the QR code on your bill or at the restaurant.",
        "cancel my order": "No, once an order is placed, it cannot be cancelled.",
        "chef": "Our elite team includes Chef Kanishka (Executive), Chef Brahan Nayagi (Sous), and Chef Haripriya (Creative).",
        "location": "We are located on Main Road, Neyveli, Tamil Nadu.",
        "dosa":"yes we have two types of dosa-masala dosa and plain dosa",
        "dosa available":"yes we have two types of dosa-masala dosa and plain dosa",
        "do you have dosa":"yes we have two types of dosa-masala dosa and plain dosa",
        "contact": "You can reach us at 7502729355 or 80151 59168.",
        "review": "You can view customer reviews in our 'Reviews' section.",
        "feedback": "Please use the 'Feedback' button to share your experience!",
        "how to contact your human agent":"get to know about them in our about us page!"
    }

    # Loop through dictionary for general answers
    for key in responses:
        if key in msg:
            return jsonify({"reply": responses[key]})

    # --- STEP 5: FINAL FALLBACK (NOT IN MENU / NOT UNDERSTOOD) ---
    # This only happens if Step 3 (Database) AND Step 4 (Dictionary) failed
    return jsonify({"reply": "contact our human agent to know about this"})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
import os


