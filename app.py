from flask import Flask, render_template, redirect, request, session, jsonify
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import login_required, get_db

app = Flask(__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)


@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] ="no-cache"
    return response



@app.route("/")
@login_required
def index():
  return render_template("index.html")



@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Clear session before user login
        session.clear()

        if not request.form.get("username"):
            return render_template("error.html", error="Please enter a username")

        if not request.form.get("password"):
            return render_template("error.html", error="Please enter a password")

        username = request.form.get("username")
        password = request.form.get("password")
        con = get_db()
        cur = con.cursor()
        cur.execute(
            "SELECT id, hash FROM users WHERE username = ?",
            (username,)
        )
        data = cur.fetchone()
        if not data:
            return redirect("/register")

        if not check_password_hash(data["hash"], password):
            return render_template("error.html", error="username/password is incorrect!")

        session["user_id"] = data["id"]
        
        return redirect("/")
    else:
        return render_template("login-signup.html", login=True)



@app.route("/logout")
def logout():
    # Clear session
    session.clear()
    return redirect("/login")



@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        if not username:
            return render_template("error.html", error="Please enter a username")

        if not request.form.get("password"):
            return render_template("error.html", error="Please enter a password")

        if not request.form.get("confirmation"):
            return render_template("error.html", error="Please retype your password!")

        if request.form.get("password") != request.form.get("confirmation"):
            return render_template("error.html")

        con = get_db()
        cur = con.cursor()
        info = cur.execute(
            "SELECT username FROM users WHERE username = ?",
            (username,)
        )
        check = info.fetchone()
        if check:
            return render_template("error.html", error="username already in use!")
        
        hash = generate_password_hash(request.form.get("password"), method="scrypt", salt_length=16)
        cur.execute(
            "INSERT INTO users (username, hash) VALUES(?, ?)",
              (username, hash,)
              )
        con.commit()
        return redirect("/")
    else:
        return render_template("login-signup.html", login=False)



@app.route("/profile/<int:user_id>")
@login_required
def profile(user_id):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT username FROM users WHERE id = ? ", (user_id,))
    data = cur.fetchone()
    if not data:
        return render_template("error.html", error="Profile doesn't exist!")
    username = data["username"]
    return render_template("profile.html", username=username, profile_id=user_id)



""" DISABLED FUNCTION
@app.route("/find")
@login_required
def find():
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT id, username FROM users WHERE id != ?",
         (session["user_id"],)
    )
    users_data = cur.fetchall()
    return render_template("find.html", users_data=users_data)
    DISABLED FUNCTION """



@app.route("/search", methods=["GET", "POST"])
@login_required
def search():
    # Since we are fetching from search.html we use GET
    if request.method == "GET":
        query = request.args.get("username")

        # If user entered nothing
        if query is None:
            return render_template("search.html")

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT username, id FROM users WHERE id != ? AND username LIKE ?",
                    (session["user_id"], f"{query}%",)
        )
        users_data = cur.fetchall()

        # users_data contain sqlite3.rows which are unusable by js so we have to turn each row into dict and turn it into json
        return jsonify([dict(row) for row in users_data])
    else:
        return render_template("search.html")



@app.route("/request", methods=["POST"])
def requestf():
    
    sender_id = request.form.get("sender_id")
    receiver_id = request.form.get("receiver_id")
    status = request.form.get("status")
    profile_id = request.form.get("profile_id")

    con = get_db()
    cur = con.cursor()

    if status == "pending":
        cur.execute("SELECT * FROM friend_requests WHERE sender_id = ? AND receiver_id = ?",
                    (session["user_id"], receiver_id))
        data = cur.fetchone()
        if data:
            return render_template("error.html", error="You can only send friend request once!")
        cur.execute("INSERT INTO friend_requests(sender_id, receiver_id, status) VALUES(?, ?, ?)",
                    (sender_id, receiver_id, status,)
        )
        con.commit()
        return redirect(f"/profile/{receiver_id}")
    
    elif status == "accepted":
        cur.execute("UPDATE friend_requests SET status = ? WHERE (sender_id = ? AND receiver_id = ?) OR (receiver_id = ? AND sender_id = ?)",
                    (status, sender_id, receiver_id, sender_id, receiver_id,)
        )
        if cur.rowcount == 0:
            return render_template("error.html", error="SOMETHING WENT WRONG!")
        con.commit()
        return redirect(f"/profile/{profile_id}")
        
        

@app.route("/fricheck", methods=["GET", "POST"])
@login_required
def fricheck():
    if request.method == "GET":
        friend_id = request.args.get("user_id")
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT status, sender_id, receiver_id FROM friend_requests WHERE (sender_id = ? AND receiver_id = ?) OR (receiver_id = ? AND sender_id = ?)",
                    (session["user_id"], friend_id, session["user_id"], friend_id,)
        )
        data = cur.fetchone()
        print("DATA:", data)
        if not data:
            return {
                "status": "strangers"
            }
        # Decide whether if the current user is the one who sent friend request or not
        sender_id = data["sender_id"]
        receiver_id = data["receiver_id"]
        if session["user_id"] == sender_id:
            direction = "sent"
        else:
            direction = "received"

        status = data["status"].lower()
        if status == "friends":
            return {
                "status": "friends",
                "direction": direction,
                "sender_id": sender_id,
                "receiver_id": receiver_id
            }
        elif status == "pending":
            return {
                "status": "pending",
                "direction": direction,
                "sender_id": sender_id,
                "receiver_id": receiver_id
            }
        elif status == "accepted":
            return {
                "status": "friends",
                "direction": direction                 
            }


@app.route("/cancel", methods=["GET", "POST"])
@login_required
def cancel():
    if request.method == "POST":
        sender_id = request.form.get("sender_id")
        receiver_id = request.form.get("receiver_id")
        print(sender_id, receiver_id)
        con = get_db()
        cur = con.cursor()
        cur.execute("DELETE FROM friend_requests WHERE (sender_id = ? AND receiver_id = ?) OR (receiver_id = ? AND sender_id = ?)",
                    (sender_id, receiver_id, sender_id, receiver_id,)
        )
        con.commit()

        return redirect(f"/profile/{receiver_id}")
    else:
        return render_template("error.html")