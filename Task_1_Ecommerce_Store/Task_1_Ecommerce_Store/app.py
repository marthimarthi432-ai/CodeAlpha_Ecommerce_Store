from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB = Path(__file__).with_name("store.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, description TEXT,
            price REAL, image TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, items TEXT, total REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        if con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            sample = [
                ("Classic Sneakers","Comfortable everyday sneakers.",1499,"https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=700"),
                ("Canvas Backpack","A practical backpack for college and travel.",999,"https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=700"),
                ("Minimal Watch","A clean everyday wristwatch.",1899,"https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=700"),
                ("Wireless Headphones","Enjoy music with rich sound.",2299,"https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=700")
            ]
            con.executemany("INSERT INTO products(name,description,price,image) VALUES(?,?,?,?)", sample)

@app.route("/")
def index():
    with db() as con: products = con.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template("index.html", products=products, cart_count=sum(session.get("cart", {}).values()))

@app.route("/product/<int:product_id>")
def product(product_id):
    with db() as con: item = con.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not item: return "Product not found", 404
    return render_template("product.html", item=item)

@app.post("/cart/add/<int:product_id>")
def add_cart(product_id):
    cart = session.get("cart", {})
    key = str(product_id); cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    flash("Product added to cart.")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart")
def cart():
    cart_data=[]; total=0
    with db() as con:
        for pid, qty in session.get("cart", {}).items():
            item=con.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            if item:
                subtotal=item["price"]*qty; total+=subtotal
                cart_data.append({"item":item,"qty":qty,"subtotal":subtotal})
    return render_template("cart.html", cart_data=cart_data, total=total)

@app.post("/cart/remove/<int:product_id>")
def remove_cart(product_id):
    cart=session.get("cart", {}); cart.pop(str(product_id), None); session["cart"]=cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET","POST"])
def checkout():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if not name: flash("Please enter your name."); return redirect(url_for("checkout"))
        cart=session.get("cart", {}); lines=[]; total=0
        with db() as con:
            for pid,qty in cart.items():
                item=con.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
                if item: lines.append(f'{item["name"]} x {qty}'); total += item["price"]*qty
            if not lines: flash("Your cart is empty."); return redirect(url_for("index"))
            cur=con.execute("INSERT INTO orders(customer,items,total) VALUES(?,?,?)",(name,", ".join(lines),total))
            order_id=cur.lastrowid
        session["cart"]={}; return render_template("success.html", order_id=order_id, total=total)
    return render_template("checkout.html")

if __name__=="__main__":
    init_db()
    app.run(debug=True)
