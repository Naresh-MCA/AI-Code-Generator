from flask import Flask, render_template, request, redirect, url_for, session, flash
import google.generativeai as genai
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Simple in-memory user store
users = {}

# Set your Gemini API key

#genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
genai.configure(api_key="AIzaSyBzzYrjEdJ0m3zAvlP9J0y4DzXht8u-GaQ")

model = genai.GenerativeModel("gemini-1.5-flash")

@app.route('/')
def index():
    return render_template("index.html")

@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if username in users:
            flash("Username already exists!", "danger")
        else:
            users[username] = password
            flash("Registration successful!", "success")
            return redirect(url_for("login"))
    return render_template("register.html")

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if users.get(username) == password:
            session["user"] = username
            return redirect(url_for("generate"))
        else:
            flash("Invalid credentials", "danger")
    return render_template("login.html")

@app.route('/logout')
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))

@app.route('/generate', methods=["GET", "POST"])
def generate():
    if "user" not in session:
        return redirect(url_for("login"))

    generated_code = ""
    if request.method == "POST":
        prompt = request.form["prompt"]
        language = request.form["language"]
        try:
            ai_prompt = f"""Generate {language} code based on the following description:
{prompt}

IMPORTANT: Return ONLY the code. Do not include any explanations or additional text."""
            response = model.generate_content(ai_prompt)
            generated_code = response.text
        except Exception as e:
            generated_code = f"Error: {str(e)}"
    return render_template("generate.html", code=generated_code)

if __name__ == '__main__':
    app.run(debug=True)
