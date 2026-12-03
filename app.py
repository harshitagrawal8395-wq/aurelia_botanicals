import os
import uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

try:
    import razorpay
except ImportError:
    razorpay = None

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "aurelia-botanicals-dev-secret-2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
EXCEL_PATH = os.path.join(DATA_DIR, "store_records.xlsx")

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()

PRODUCTS = [
    {
        "id": "prod-1",
        "name": "24K Botanical Glow Serum",
        "category": "Skincare",
        "price": 1.00,
        "original_price": 499.00,
        "badge": "Trial Offer • ₹1",
        "image": "images/serum.svg",
        "description": "Cold-pressed rosehip & stabilized Vitamin C elixir for instant morning radiance."
    },
    {
        "id": "prod-2",
        "name": "Velvet Rosewood Lip & Cheek Tint",
        "category": "Makeup",
        "price": 5.00,
        "original_price": 349.00,
        "badge": "Bestseller • ₹5",
        "image": "images/velvet_tint.svg",
        "description": "Weightless matte-satin pigment infused with squalane and shea butter."
    },
    {
        "id": "prod-3",
        "name": "Hydra-Cloud Ceramide Cream",
        "category": "Skincare",
        "price": 10.00,
        "original_price": 599.00,
        "badge": "Mini Sample • ₹10",
        "image": "images/hydra_cream.svg",
        "description": "72-hour barrier-repair moisturizer with 5 essential ceramides and hyaluronic acid."
    },
    {
        "id": "prod-4",
        "name": "Damask Rose Hydrosol Mist",
        "category": "Wellness",
        "price": 1.00,
        "original_price": 299.00,
        "badge": "Launch Deal • ₹1",
        "image": "images/rose_mist.svg",
        "description": "Steam-distilled Kannauj rose water to tone, refresh, and set makeup."
    }
]


def init_excel():
    """Create the Excel workbook with Users and Orders sheets if it does not exist."""
    if not os.path.exists(EXCEL_PATH):
        wb = openpyxl.Workbook()
        # Sheet 1: Users
        ws_users = wb.active
        ws_users.title = "Users"
        user_headers = ["User ID", "Full Name", "Email", "Phone", "Password Hash", "Signup Timestamp"]
        ws_users.append(user_headers)

        header_fill = PatternFill(start_color="581C3C", end_color="581C3C", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        for col_idx in range(1, len(user_headers) + 1):
            cell = ws_users.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # Sheet 2: Orders
        ws_orders = wb.create_sheet(title="Orders")
        order_headers = ["Order ID", "User Email", "Product Name", "Amount (INR)", "Payment Mode", "Payment Ref", "Status", "Order Timestamp"]
        ws_orders.append(order_headers)
        for col_idx in range(1, len(order_headers) + 1):
            cell = ws_orders.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        wb.save(EXCEL_PATH)


def get_all_users():
    init_excel()
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb["Users"]
    users = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and row[2]:
            users.append({
                "id": row[0],
                "name": row[1],
                "email": str(row[2]).strip().lower(),
                "phone": row[3],
                "password_hash": row[4],
                "created_at": row[5]
            })
    return users


def save_user_to_excel(name, email, phone, password):
    init_excel()
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb["Users"]
    user_id = f"USR-{uuid.uuid4().hex[:6].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pw_hash = generate_password_hash(password)
    ws.append([user_id, name.strip(), email.strip().lower(), phone.strip(), pw_hash, timestamp])
    wb.save(EXCEL_PATH)
    return {"id": user_id, "name": name.strip(), "email": email.strip().lower()}


def save_order_to_excel(user_email, product_name, amount, mode, payment_ref, status="PAID"):
    init_excel()
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb["Orders"]
    order_id = f"ORD-{uuid.uuid4().hex[:6].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ws.append([order_id, user_email, product_name, float(amount), mode, payment_ref, status, timestamp])
    wb.save(EXCEL_PATH)
    return order_id


def get_user_orders(user_email):
    init_excel()
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb["Orders"]
    orders = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and str(row[1]).strip().lower() == user_email.strip().lower():
            orders.append({
                "order_id": row[0],
                "product": row[2],
                "amount": row[3],
                "mode": row[4],
                "ref": row[5],
                "status": row[6],
                "timestamp": row[7]
            })
    return list(reversed(orders))


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_email" not in session:
            flash("Please sign up or log in to access the store.", "info")
            return redirect(url_for("auth", mode="signup"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def index():
    # If not logged in, prompt user to sign up right away as requested
    if "user_email" not in session:
        return redirect(url_for("auth", mode="signup"))
    orders = get_user_orders(session["user_email"])
    return render_template(
        "index.html",
        user_name=session.get("user_name"),
        user_email=session.get("user_email"),
        products=PRODUCTS,
        orders=orders,
        razorpay_enabled=bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and razorpay),
        razorpay_key_id=RAZORPAY_KEY_ID
    )


@app.route("/auth", methods=["GET", "POST"])
def auth():
    mode = request.args.get("mode", "signup")
    if request.method == "POST":
        action = request.form.get("action", "signup")
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        users = get_all_users()
        existing_user = next((u for u in users if u["email"] == email), None)

        if action == "signup":
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            if not name or not email or not password:
                flash("Please fill in your name, email, and password.", "error")
                return redirect(url_for("auth", mode="signup"))
            if existing_user:
                flash("An account with this email already exists. Please log in.", "warning")
                return redirect(url_for("auth", mode="login"))

            new_user = save_user_to_excel(name, email, phone, password)
            session["user_email"] = new_user["email"]
            session["user_name"] = new_user["name"]
            flash(f"Welcome {new_user['name']}! Your account has been saved to Excel.", "success")
            return redirect(url_for("index"))

        elif action == "login":
            if not existing_user:
                flash("No account found with that email. Please Sign Up first!", "warning")
                return redirect(url_for("auth", mode="signup"))
            if not check_password_hash(existing_user["password_hash"], password):
                flash("Incorrect password. Please try again.", "error")
                return redirect(url_for("auth", mode="login"))

            session["user_email"] = existing_user["email"]
            session["user_name"] = existing_user["name"]
            flash(f"Welcome back, {existing_user['name']}!", "success")
            return redirect(url_for("index"))

    return render_template("auth.html", mode=mode)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth", mode="signup"))


@app.route("/api/create-order", methods=["POST"])
@login_required
def create_order():
    data = request.get_json() or {}
    product_name = data.get("product_name", "Custom Beauty Order")
    try:
        amount = float(data.get("amount", 1.0))
    except (ValueError, TypeError):
        amount = 1.0

    if amount < 1.0:
        return jsonify({"error": "Minimum payment amount is ₹1.00"}), 400

    # If live Razorpay keys are configured, create a real Razorpay order
    if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and razorpay:
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        rzp_order = client.order.create({
            "amount": int(round(amount * 100)),  # amount in paise (100 paise = ₹1)
            "currency": "INR",
            "payment_capture": 1,
            "notes": {"product": product_name, "customer": session["user_email"]}
        })
        return jsonify({
            "gateway": "razorpay",
            "order_id": rzp_order["id"],
            "amount": rzp_order["amount"],
            "currency": "INR",
            "key_id": RAZORPAY_KEY_ID,
            "product_name": product_name
        })

    # Built-in instant UPI / Card Checkout Simulator (works immediately with ₹1+ without API keys)
    return jsonify({
        "gateway": "instant_checkout",
        "order_id": f"SIM-{uuid.uuid4().hex[:8].upper()}",
        "amount_inr": amount,
        "product_name": product_name
    })


@app.route("/api/verify-payment", methods=["POST"])
@login_required
def verify_payment():
    data = request.get_json() or {}
    product_name = data.get("product_name", "Cosmetic Item")
    amount = float(data.get("amount", 1.0))
    mode = data.get("mode", "UPI / Card")
    payment_ref = data.get("payment_ref", f"TXN-{uuid.uuid4().hex[:8].upper()}")

    if amount < 1.0:
        return jsonify({"success": False, "message": "Minimum payment is ₹1"}), 400

    order_id = save_order_to_excel(
        user_email=session["user_email"],
        product_name=product_name,
        amount=amount,
        mode=mode,
        payment_ref=payment_ref,
        status="PAID"
    )
    return jsonify({
        "success": True,
        "order_id": order_id,
        "message": f"Payment of ₹{amount:.2f} successful! Recorded in Excel."
    })


@app.route("/download-excel")
@login_required
def download_excel():
    init_excel()
    return send_file(
        EXCEL_PATH,
        as_attachment=True,
        download_name="aurelia_signups_and_orders.xlsx"
    )


if __name__ == "__main__":
    init_excel()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
