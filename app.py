from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_cors import CORS
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)

app.secret_key = "supersecretkey"  # Required for session

# 🔹 MongoDB connection
try:
    client = MongoClient("mongodb+srv://sara:sara@cluster0.pqlir3m.mongodb.net/gym")
    db = client["almi_gym"]
    client.server_info() # Force connection check
except Exception as e:
    print(f"❌ MongoDB Connection Failed: {e}")

contact_collection = db["contacts"]
membership_collection = db["memberships"]
booking_collection = db["bookings"]
users_collection = db["users"]

# 🔹 Page routes
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/blog")
def blog():
    return render_template("blog.html")

@app.route("/trainers")
def trainers():
    return render_template("trainers.html")

@app.route("/programs")
def programs():
    return render_template("programs.html")

@app.route("/stories")
def stories():
    return render_template("stories.html")

@app.route("/membership")
def membership():
    return render_template("membership.html")

# 🔹 Authentication Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({"message": "Missing credentials"}), 400

        user = users_collection.find_one({"email": email})
        
        if user and check_password_hash(user['password'], password):
            session['logged_in'] = True
            session['user_email'] = email
            session['user_name'] = user.get('name', 'User') # Store name in session
            
            # Check if details are filled (e.g., check for 'age')
            details_filled = 'age' in user
            
            return jsonify({
                "message": "Login success", 
                "details_filled": details_filled
            })
        else:
            return jsonify({"message": "Invalid email or password"}), 401

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"message": "Missing credentials"}), 400

    if users_collection.find_one({"email": email}):
        return jsonify({"message": "User already exists"}), 400

    hashed_password = generate_password_hash(password)
    users_collection.insert_one({"email": email, "password": hashed_password})
    return jsonify({"message": "Registration successful"})

@app.route('/update-details', methods=['POST'])
def update_details():
    if 'user_email' not in session:
        return jsonify({"message": "Unauthorized"}), 401
        
    data = request.get_json()
    email = session['user_email']
    name = data.get('name')
    
    users_collection.update_one(
        {"email": email},
        {"$set": data}
    )
    
    if name:
        session['user_name'] = name # Update session name immediately
        
    return jsonify({"message": "Details updated successfully"})

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# 🔹 Contact form submission
@app.route("/submit-contact", methods=["POST"])
def submit_contact():
    data = request.json
    contact_collection.insert_one(data)
    
    # Email Configuration
    SENDER_EMAIL = "thangasaranya2003@gmail.com" 
    SENDER_PASSWORD = "ihro hzlp vykd gnby"  # ⚠️ IMPORTANT: Use a Google App Password here, NOT your regular login password.
    RECEIVER_EMAIL = "thangasaranya2003@gmail.com"
    
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = RECEIVER_EMAIL
        msg["Subject"] = f"New Contact Message from {data.get('name')}: {data.get('subject')}"
        
        # 🔹 Reply-To allows you to hit "Reply" and send to the visitor, not yourself
        msg.add_header("Reply-To", data.get("email")) 
        
        body = f"""
        You have received a new message from the ALMI Gym contact form.
        
        Name: {data.get('name')}
        Email: {data.get('email')}
        Subject: {data.get('subject')}
        
        Message:
        {data.get('message')}
        """
        msg.attach(MIMEText(body, "plain"))
        
        # Connect to Gmail SMTP Server
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        server.quit()
        
        print("✅ Email sent successfully!")
        
    except Exception as e:
        print(f"❌ Failed to send email: {e}")
        print("💡 Hint: If using Gmail, make sure you are using an 'App Password' and not your main password.")
        # We don't return an error to the user to avoid breaking the UI flow, 
        # but we log it. logic can be adjusted if needed.

    return jsonify({"message": "Message sent successfully"})

# 🔹 Membership join
@app.route("/join-membership", methods=["POST"])
def join_membership():
    data = request.json
    membership_collection.insert_one(data)
    return jsonify({"message": "Membership request saved"})

# 🔹 Trainer / Program booking
@app.route("/book-session", methods=["POST"])
def book_session():
    data = request.json
    booking_collection.insert_one(data)
    return jsonify({"message": "Booking successful"})

if __name__ == "__main__":
    app.run(debug=True)
