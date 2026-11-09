from flask import Flask, render_template, redirect, request, session, jsonify, flash
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from flask_socketio import SocketIO, join_room
import sqlite3
import secrets
import time
from datetime import datetime, timezone
import os
from dotenv import load_dotenv
import os

load_dotenv()

from helpers import login_required, get_db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
socketio = SocketIO(app, async_mode="threading", manage_session=False)


@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] ="no-cache"
    return response

@app.route("/health")
def health():
    return "OK", 200

@app.route("/")
@login_required
def index():
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT username, friends_id, s1.chat_id FROM friends "
        "JOIN users ON friends.friends_id = users.id "
        "JOIN chat_members AS s1 ON friends.friends_id = s1.user_id "
        "JOIN chat_members AS s2 ON friends.user_id = s2.user_id "
        "WHERE friends.user_id = ? AND s1.chat_id = s2.chat_id", 
        (session["user_id"],)
    )
    data = cur.fetchall()
    friends = [dict(row) for row in data]
    print(friends)
  
    return render_template("index.html", friends=friends)



@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Clear session before user login
        session.clear()

        info = {}

        if not request.form.get("username"):
            info["username"] = "MISSING_USERNAME"

        if not request.form.get("password"):
            info["password"] = "MISSING_PASSWORD"

        if info:
            info["status"] = "failed"
            return info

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
            info["password"] = "Password is Incorrect"
            info["status"] = "failed"
            return info

        session["user_id"] = data["id"]
        
        return {
            "status": "success"
        }
    else:
        return render_template("login-signup.html", login=True)



@app.route("/logout")
def logout():
    # Clear session
    session.clear()
    return redirect("/login")



@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        info = {}
        if not username:
            info["username"] = "MISSING_USERNAME"

        if not request.form.get("password"):
            info["password"] = "MISSING_PASSWORD"

        if not request.form.get("confirmation"):
            info["confirmation"] = "MISSING_CONFIRMATION"

        if info:
            info["status"] = "failed"
            return info

        if len(username) < 3:
            info["username"] = "Username Must Be Longer Than 2 characters"
            info["status"] = "failed"
            return info

        if request.form.get("password") != request.form.get("confirmation"):
            info["confirmation"] = "PASSWORD DOES NOT MATCH"
            info["status"] = "failed"
            return info

        con = get_db()
        cur = con.cursor()
        data = cur.execute(
            "SELECT username FROM users WHERE username = ?",
            (username,)
        )
        check = data.fetchone()
        if check:
            info["username"] = "USERNAME ALREADY EXISTS!"
            info["status"] = "failed"
            return info
        
        hash = generate_password_hash(request.form.get("password"), method="scrypt", salt_length=16)
        cur.execute(
            "INSERT INTO users (username, hash) VALUES(?, ?)",
              (username, hash,)
              )
        con.commit()
        return {
            "status": "success"
        }
    else:
        return render_template("login-signup.html", login=False)



@app.route("/profile/<int:user_id>")
@login_required
def profile(user_id):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT username, profile_picture FROM users WHERE id = ? ", (user_id,))
    data = cur.fetchone()
    if not data:
        return render_template("error.html", error="Profile doesn't exist!")
    username = data["username"]
    picture = data["profile_picture"]
    return render_template("profile.html", username=username, profile_id=user_id, picture=picture)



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



# Friend_requests
@app.route("/request", methods=["POST"])
@login_required
def requestf():
    con = get_db()
    cur = con.cursor()

    # Handle sending a new friend request.
    if request.form.get("status") == "pending":
        # Never trust the browser to tell us who the sender is.
        # The sender must always be the currently logged-in user.
        sender_id = session["user_id"]
        receiver_id = request.form.get("receiver_id")

        # User IDs should only contain digits.
        # This also prevents int(receiver_id) below from raising ValueError.
        if not receiver_id or not receiver_id.isdigit():
            return render_template("error.html", error="SOMETHING WENT WRONG!")

        # A user cannot send a friend request to themselves.
        if sender_id == int(receiver_id):
            return render_template("error.html", error="SOMETHING WENT WRONG!")

        # Make sure the target user actually exists.
        cur.execute(
            "SELECT * FROM users WHERE id = ?",
            (receiver_id,)
        )

        data = cur.fetchone()
        if not data:
            return render_template("error.html", error="User doesn't exist!")

        # Check the reverse direction first.
        # This prevents A -> B and B -> A requests from existing at the same time.
        cur.execute(
            "SELECT * FROM friend_requests WHERE sender_id = ? AND receiver_id = ?",
            (receiver_id, sender_id)
        )

        data = cur.fetchone()
        if data:
            return render_template("error.html", error="SOMETHING WENT WRONG!")

        status = "pending"

        # Check whether this user has already sent a request to the target user.
        cur.execute(
            "SELECT * FROM friend_requests WHERE sender_id = ? AND receiver_id = ?",
            (session["user_id"], receiver_id)
        )

        data = cur.fetchone()
        if data:
            return render_template(
                "error.html",
                error="You can only send friend request once!"
            )

        # All checks passed, so create the pending friend request.
        cur.execute(
            "INSERT INTO friend_requests(sender_id, receiver_id, status) VALUES(?, ?, ?)",
            (sender_id, receiver_id, status,)
        )

        con.commit()
        return redirect(f"/profile/{receiver_id}")

    # Handle accepting an existing friend request.
    elif request.form.get("status") == "accepted":

        # Only find a pending request where the currently logged-in user
        # is the receiver. This prevents someone from accepting a request
        # that wasn't actually sent to them.
        cur.execute(
            "SELECT sender_id, receiver_id FROM friend_requests "
            "WHERE sender_id = ? AND receiver_id = ? AND status = 'pending'",
            (request.form.get("sender_id"), session["user_id"],)
        )

        data = cur.fetchone()

        # No valid pending request exists between these users.
        if not data:
            return render_template("error.html", error="SOMETHING WENT WRONG!")

        # Use the IDs retrieved from the database instead of trusting
        # sender/receiver information supplied by the browser.
        sender_id = data["sender_id"]
        receiver_id = data["receiver_id"]

        status = "accepted"


        # Store the friendship in both directions so either user can
        # efficiently look up their own friends.
        try:
            # Mark the pending request as accepted.
            # Checking for 'pending' again ensures an already-processed request
            # cannot be accepted again.
            cur.execute(
                "UPDATE friend_requests SET status = ? "
                "WHERE sender_id = ? AND receiver_id = ? AND status = 'pending'",
                (status, sender_id, receiver_id,)
            )
            
            # If nothing was updated, the request was no longer valid/pending.
            if cur.rowcount == 0:
                return render_template("error.html", error="SOMETHING WENT WRONG!")
            
            cur.execute(
                "INSERT INTO friends(user_id, friends_id) VALUES(?, ?)",
                (sender_id, receiver_id,)
            )

            cur.execute(
                "INSERT INTO friends(user_id, friends_id) VALUES(?, ?)",
                (receiver_id, sender_id,)
            )

            cur.execute(
                "INSERT INTO chats(timestamp) VALUES(?)", 
                (time.time(),)
                )
            chat_id = cur.lastrowid
            cur.execute(
                "INSERT INTO chat_members(chat_id, user_id) VALUES(?, ?), (?, ?)",
                (chat_id, sender_id, chat_id, receiver_id,)
            )

            con.commit()

        except sqlite3.IntegrityError:
            con.rollback()
            return render_template("error.html", error="SOMETHING WENT WRONG!")


        return redirect(f"/profile/{sender_id}")
    else:
        return render_template("error.html", error="SOMETHING WENT WRONG!")
        
        

@app.route("/fricheck", methods=["GET", "POST"])
@login_required
def fricheck():
    if request.method == "GET":
        friend_id = request.args.get("user_id")
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT status, sender_id, receiver_id FROM friend_requests "
                    "WHERE (sender_id = ? AND receiver_id = ?)" 
                    "OR (receiver_id = ? AND sender_id = ?)",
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
        # The logged-in user is always the one performing the action.
        sender_id = session["user_id"]

        # The browser only tells us who the other user is.
        receiver_id = request.form.get("receiver_id")
        if not receiver_id or not receiver_id.isdigit():
            return render_template("error.html", error="SOMETHING WENT WRONG!")

        con = get_db()
        cur = con.cursor()

        # Find the relationship in either direction.
        # This is needed because accepted friendships are stored both ways,
        # while a pending request only exists in one direction.
        cur.execute(
            "SELECT status FROM friend_requests "
            "WHERE (sender_id = ? AND receiver_id = ?) "
            "OR (receiver_id = ? AND sender_id = ?)",
            (sender_id, receiver_id, sender_id, receiver_id,)
        )

        status = cur.fetchone()

        # There is no relationship between these users.
        if not status:
            return render_template(
                "error.html",
                error="SOMETHING WENT WRONG!"
            )

        status = status["status"]

        # Remove the friend request.
        cur.execute(
            "DELETE FROM friend_requests "
            "WHERE (sender_id = ? AND receiver_id = ?) "
            "OR (receiver_id = ? AND sender_id = ?)",
            (sender_id, receiver_id, sender_id, receiver_id,)
        )

        # If they were friends, also remove both friendship rows.
        if status == "accepted":

            cur.execute(
                "DELETE FROM friends "
                "WHERE (user_id = ? AND friends_id = ?) "
                "OR (user_id = ? AND friends_id = ?)",
                (sender_id, receiver_id, receiver_id, sender_id,)
            )

        con.commit()

        return redirect(f"/profile/{receiver_id}")

    else:
        return render_template("error.html")

@app.route("/profile-upload", methods=["POST"])
@login_required
def profile_upload():
    if request.method == "POST":
        image = request.files["profile_picture"]
        
        if image.filename == "":
            return render_template("error.html", error="You Need To Upload At Least 1 Image")

        allowed_extension = {"png", "jpg", "jpeg", "webp"}
        extension = image.filename.rsplit(".", 1)[1].lower()
        if extension not in allowed_extension:
            return render_template("error.html", error="Please Upload An Image")

        image.filename = secrets.token_hex(16) + "." + extension

        con = get_db()
        cur = con.cursor()
        cur.execute("UPDATE users SET profile_picture = ? WHERE id = ?", 
                    (image.filename, session["user_id"],)
        )
        con.commit()
        image.save(f"static/users-profile-images/{image.filename}")
        return redirect(f"/profile/{session["user_id"]}")

@app.route("/chat/<int:chat_id>")
@login_required
def chatbox(chat_id):
    if not is_chat_member(chat_id, session["user_id"]):
        return render_template("error.html", error="SOMETHING WENT WRONG!")
    return render_template("chatbox.html", chat_id=chat_id)


def is_chat_member(chat_id, user_id):
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT 1 FROM chat_members WHERE chat_id = ? AND user_id = ?",
        (chat_id, user_id)
    )
    return cur.fetchone() is not None


@socketio.on("join_chat")
def join_chat(data):
    chat_id = data.get("chat_id") if isinstance(data, dict) else None
    if not session.get("user_id") or type(chat_id) is not int:
        return {"status": "error"}
    if not is_chat_member(chat_id, session["user_id"]):
        return {"status": "error"}
    join_room(str(chat_id))
    return {"status": "ok"}


@app.route("/load_profile_pictures/<int:chat_id>")
@login_required
def load_profile_pictures(chat_id):
    if not is_chat_member(chat_id, session["user_id"]):
        return {"error": "Conversation not found"}, 403
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT id, profile_picture FROM users "
        "JOIN chat_members ON users.id = chat_members.user_id "
        "WHERE chat_id = ?",
        (chat_id,)
    )
    data = cur.fetchall()
    profile_pictures = {
        row["id"]: row["profile_picture"]
        for row in data
    }
    print(profile_pictures)
    return profile_pictures

@app.route("/load_usernames/<int:chat_id>")
@login_required
def load_username(chat_id):
    if not is_chat_member(chat_id, session["user_id"]):
        return {"error": "Conversation not found"}, 403
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT username FROM users "
        "JOIN chat_members ON users.id = chat_members.user_id "
        "WHERE chat_id = ? AND chat_members.user_id != ?",
        (chat_id, session["user_id"],)
    )
    data = cur.fetchall()
    usernames = [list(row) for row in data]
    return usernames


@app.route("/messages/<int:chat_id>")
@login_required
def messages(chat_id):
    if not is_chat_member(chat_id, session["user_id"]):
        return {"error": "Conversation not found"}, 403
    latest_id = request.args.get("after", 0, type=int)
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT id, message, sender_id, timestamp FROM messages "
        "WHERE chat_id = ? AND id > ? ORDER BY id",
        (chat_id, latest_id)
    )
    data = cur.fetchall()
    return jsonify([dict(row) for row in data])
    


@app.route("/send_message/<int:chat_id>", methods=["POST"])
@login_required
def send_message(chat_id):
    if request.method == "POST":
        if not is_chat_member(chat_id, session["user_id"]):
            return {"error": "Conversation not found"}, 403
        message = request.form.get("message")
        if not message:
            return ""
        timestamp = time.time()
        con = get_db()
        cur = con.cursor()
        cur.execute(
            "INSERT INTO messages(chat_id, sender_id, timestamp, message) " 
            "VALUES(?, ?, ?, ?)",
            (chat_id, session["user_id"], timestamp, message,)
        )
        message_data = {
            "id": cur.lastrowid,
            "message": message,
            "sender_id": session["user_id"],
            "timestamp": timestamp,
        }
        con.commit()
        socketio.emit("new_message", message_data, to=str(chat_id))
        return ""

@app.route("/notification")
@login_required
def notifications():
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT sender_id, status, profile_picture "
        "FROM friend_requests "
        "JOIN users ON friend_requests.sender_id = users.id "
        "WHERE receiver_id = ? AND status = 'pending'",
        (session["user_id"],)
    )
    data = cur.fetchall()
    data = [dict(row) for row in data]
    print(data)
    return jsonify(data)


if __name__ == "__main__":
    socketio.run(app)