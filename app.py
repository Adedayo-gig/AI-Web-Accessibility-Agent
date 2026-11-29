from flask import Flask, request, jsonify, session, send_from_directory
import re
import uuid

app = Flask(__name__)
app.secret_key = "ai-web-agent-demo-secret-key"

products = [
    {
        "name": "Black Running Shoe",
        "colour": "black",
        "price": 12000,
        "sizes": ["40", "41", "42", "43", "44", "45"],
        "description": "Comfortable black running shoe for everyday use."
    },
    {
        "name": "White Sports Shoe",
        "colour": "white",
        "price": 10000,
        "sizes": ["40", "41", "42", "43"],
        "description": "Lightweight white sports shoe."
    },
    {
        "name": "Black Leather Shoe",
        "colour": "black",
        "price": 20000,
        "sizes": ["42", "43", "44", "45"],
        "description": "Smart black leather shoe."
    }
]


def get_cart():
    return session.get("cart", [])


def cart_summary():
    cart = get_cart()

    if not cart:
        return "Your shopping cart is empty. Your total is zero naira."

    total = 0
    answer = "Your shopping cart contains: "

    for item in cart:
        subtotal = item["price"] * item["quantity"]
        total += subtotal
        size = f", size {item['size']}" if item.get("size") else ""

        answer += (
            f"{item['name']}{size}, quantity "
            f"{item['quantity']}, price {item['price']:,} naira. "
        )

    return answer + f"Your total is {total:,} naira."


def add_to_cart(product, size=None):
    if size and size not in product["sizes"]:
        return "That size is not available for this shoe."

    cart = get_cart()

    for item in cart:
        if item["name"] == product["name"] and item.get("size") == size:
            item["quantity"] += 1
            session["cart"] = cart
            session.modified = True

            return (
                f"Another {product['name']} has been added. "
                f"Quantity is now {item['quantity']}."
            )

    cart.append({
        "name": product["name"],
        "price": product["price"],
        "size": size,
        "quantity": 1
    })

    session["cart"] = cart
    session.modified = True

    size_text = f", size {size}" if size else ""

    return f"{product['name']}{size_text} has been added to your cart."


def remove_from_cart(product_name):
    cart = get_cart()

    for item in cart:
        if product_name.lower() in item["name"].lower():
            cart.remove(item)
            session["cart"] = cart
            session.modified = True

            return f"{item['name']} has been removed from your cart."

    return "I could not find that product in your cart."


def answer_question(question):
    question = question.lower().strip()

    corrections = {
        "sheo": "shoe",
        "shoo": "shoe",
        "shose": "shoes",
        "runnig": "running",
        "runing": "running",
        "lether": "leather",
        "blak": "black",
        "wite": "white"
    }

    for wrong, correct in corrections.items():
        question = re.sub(r"\b" + wrong + r"\b", correct, question)

    if not question:
        return "Please enter a request."

    clear_commands = [
        "clear cart",
        "clear my cart",
        "clear the cart",
        "clear my shopping cart",
        "empty cart",
        "empty my cart",
        "empty the cart",
        "empty my shopping cart",
        "delete my cart",
        "delete the cart",
        "clear shopping cart",
        "empty shopping cart"
    ]

    if any(command in question for command in clear_commands):
        session["cart"] = []
        session.modified = True
        return "Your shopping cart has been cleared. Your total is zero naira."

    if "remove" in question and "cart" in question:
        for product in products:
            if product["name"].lower() in question:
                return remove_from_cart(product["name"])

        return "Please mention the full product name you want to remove."

    if "cart" in question and any(
        word in question.split()
        for word in ["show", "see", "view", "check", "display", "what", "list"]
    ):
        return cart_summary()

    if "how many" in question or "number of products" in question:
        return f"There are {len(products)} products available."

    if any(term in question for term in [
        "list all",
        "show all products",
        "what products"
    ]):
        return "Available products: " + "; ".join(
            f"{p['name']} for {p['price']:,} naira"
            for p in products
        )

    if any(term in question for term in [
        "cheapest",
        "lowest price",
        "lowest cost"
    ]):
        cheapest = min(products, key=lambda p: p["price"])

        return (
            f"The cheapest shoe is {cheapest['name']}, "
            f"priced at {cheapest['price']:,} naira."
        )

    product_keywords = [
        "shoe", "shoes", "black", "white", "product",
        "products", "sneaker", "sneakers", "running",
        "leather", "sports"
    ]

    if any(word in question.split() for word in product_keywords):
        matches = products.copy()

        if "running" in question:
            matches = [
                p for p in matches
                if "Running" in p["name"]
            ]

        elif "leather" in question:
            matches = [
                p for p in matches
                if "Leather" in p["name"]
            ]

        elif "sports" in question:
            matches = [
                p for p in matches
                if "Sports" in p["name"]
            ]

        if "black" in question.split():
            matches = [
                p for p in matches
                if p["colour"] == "black"
            ]

        elif "white" in question.split():
            matches = [
                p for p in matches
                if p["colour"] == "white"
            ]

        size_match = re.search(
            r"\bsize\s*(\d{2})\b|\b(\d{2})\s*size\b",
            question
        )

        requested_size = None

        if size_match:
            requested_size = size_match.group(1) or size_match.group(2)

            matches = [
                p for p in matches
                if requested_size in p["sizes"]
            ]

        price_match = re.search(
            r"(?:below|under|less than|up to|not more than|max(?:imum)?(?: price)?)\s*₦?\s*([\d,]+)",
            question
        )

        if price_match:
            maximum = int(
                price_match.group(1).replace(",", "")
            )

            matches = [
                p for p in matches
                if p["price"] <= maximum
            ]

        add_requested = (
            ("add" in question and "cart" in question)
            or "buy it" in question
        )

        if not matches:
            return "Sorry, I could not find a shoe matching those conditions."

        if add_requested:
            if len(matches) > 1:
                return (
                    "I found multiple matching shoes: "
                    + ", ".join(p["name"] for p in matches)
                    + ". Please specify which one you want."
                )

            return add_to_cart(matches[0], requested_size)

        answer = "I found these matching shoes: "

        for product in matches:
            answer += (
                f"{product['name']}, priced at "
                f"{product['price']:,} naira. "
            )

            if requested_size:
                answer += f"Size {requested_size} is available. "

            elif "size" in question or "sizes" in question:
                answer += (
                    "Available sizes are "
                    + ", ".join(product["sizes"])
                    + ". "
                )

        return answer

    return (
        "I can help you find shoes, check prices and sizes, "
        "and manage your shopping cart."
    )


# MAIN HOMEPAGE - SHOPPING STORE
@app.route("/")
def home():
    return send_from_directory(app.root_path, "jumia_demo.html")


# ORIGINAL STANDALONE AGENT
@app.route("/agent")
def original_agent():
    return send_from_directory(app.root_path, "original_agent.html")


# JUMIA-STYLE DEMO
@app.route("/jumia-demo")
def jumia_demo():
    return send_from_directory(app.root_path, "jumia_demo.html")


# AI AGENT CHAT
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = data.get("message", "")

    if not isinstance(question, str):
        return jsonify({"error": "Invalid message."}), 400

    return jsonify({
        "answer": answer_question(question)
    })


# VIEW CART
@app.route("/cart")
def view_cart():
    cart = get_cart()

    total = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    return jsonify({
        "cart": cart,
        "total": total,
        "summary": cart_summary()
    })


# ADD PRODUCT
@app.route("/add-to-cart", methods=["POST"])
def add_product_route():
    data = request.get_json(silent=True) or {}

    name = data.get("name")
    size = data.get("size")

    product = next(
        (p for p in products if p["name"] == name),
        None
    )

    if not product:
        return jsonify({
            "answer": "Product not found."
        }), 404

    if not isinstance(size, str) or size not in product["sizes"]:
        return jsonify({
            "answer": "Please select an available shoe size."
        }), 400

    return jsonify({
        "answer": add_to_cart(product, size)
    })


# CHECKOUT
@app.route("/checkout", methods=["POST"])
def checkout():
    cart = get_cart()

    if not cart:
        return jsonify({
            "success": False,
            "message": "Your shopping cart is empty. Please add a product before checkout."
        }), 400

    total = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    order_number = "ORD-" + uuid.uuid4().hex[:8].upper()

    order = {
        "order_number": order_number,
        "items": [item.copy() for item in cart],
        "total": total,
        "status": "Confirmed"
    }

    orders = session.get("orders", [])
    orders.append(order)

    session["orders"] = orders
    session["cart"] = []
    session.modified = True

    return jsonify({
        "success": True,
        "message": (
            f"Your order has been confirmed. "
            f"Your order number is {order_number}. "
            f"Your total is {total:,} naira."
        ),
        "order": order
    })


# ORDER HISTORY
@app.route("/orders")
def view_orders():
    return jsonify({
        "orders": session.get("orders", [])
    })


# CANCEL ORDER
@app.route("/cancel-order", methods=["POST"])
def cancel_order():
    data = request.get_json(silent=True) or {}
    order_number = data.get("order_number")

    orders = session.get("orders", [])

    for order in orders:
        if order["order_number"] == order_number:

            if order["status"] == "Cancelled":
                return jsonify({
                    "success": False,
                    "message": "This order has already been cancelled."
                }), 400

            order["status"] = "Cancelled"

            session["orders"] = orders
            session.modified = True

            return jsonify({
                "success": True,
                "message": f"Order {order_number} has been cancelled successfully."
            })

    return jsonify({
        "success": False,
        "message": "Order not found."
    }), 404


# SIMULATED PAYMENT
@app.route("/pay-order", methods=["POST"])
def pay_order():
    data = request.get_json(silent=True) or {}

    order_number = data.get("order_number")
    payment_method = data.get("payment_method")

    allowed_methods = [
        "Card (Demo)",
        "Bank Transfer (Demo)",
        "Cash on Delivery"
    ]

    if payment_method not in allowed_methods:
        return jsonify({
            "success": False,
            "message": "Please select a valid payment method."
        }), 400

    orders = session.get("orders", [])

    for order in orders:
        if order["order_number"] == order_number:

            if order["status"] == "Cancelled":
                return jsonify({
                    "success": False,
                    "message": "This order has been cancelled."
                }), 400

            if order.get("payment_status") in [
                "Successful (Demo)",
                "Pending - Pay on Delivery"
            ]:
                return jsonify({
                    "success": False,
                    "message": "Payment has already been processed."
                }), 400

            order["payment_method"] = payment_method

            if payment_method == "Cash on Delivery":
                order["payment_status"] = "Pending - Pay on Delivery"
            else:
                order["payment_status"] = "Successful (Demo)"

            session["orders"] = orders
            session.modified = True

            return jsonify({
                "success": True,
                "message": (
                    f"Payment update for order {order_number}: "
                    f"{order['payment_status']}."
                ),
                "order": order
            })

    return jsonify({
        "success": False,
        "message": "Order not found."
    }), 404


if __name__ == "__main__":
    app.run(debug=True)