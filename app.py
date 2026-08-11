from flask import Flask, render_template, request, redirect, session
from db import engine, Base, SessionLocal
import models
import PyPDF2
import docx
import json
from ai import analyze_resume


app = Flask(__name__)
app.secret_key = "Secret@123"


# Create all tables
Base.metadata.create_all(bind=engine)

#Home
@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")

# Forget Password
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    # STEP 1:
    # User enters email
    if request.method == "POST":

        email = request.form.get("email")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        db = SessionLocal()

        try:

            user = db.query(models.User).filter_by(
                email=email
            ).first()

            # Email does not exist
            if not user:

                return render_template(
                    "forgot_password.html",
                    error="This email is not registered. Please sign up first.",
                    reset_mode=False
                )

            # STEP 2:
            # User has entered new password
            if new_password is not None:

                if new_password != confirm_password:

                    return render_template(
                        "forgot_password.html",
                        error="Passwords do not match.",
                        reset_mode=True,
                        email=email
                    )

                if len(new_password) < 6:

                    return render_template(
                        "forgot_password.html",
                        error="Password must contain at least 6 characters.",
                        reset_mode=True,
                        email=email
                    )

                # Update password
                user.password = new_password

                db.commit()

                return render_template(
                    "forgot_password.html",
                    success="Password reset successfully. You can now login.",
                    reset_mode=False
                )

            # STEP 1 successful
            return render_template(
                "forgot_password.html",
                reset_mode=True,
                email=email
            )

        except Exception as e:

            db.rollback()

            return render_template(
                "forgot_password.html",
                error=f"Error resetting password: {str(e)}",
                reset_mode=False
            )

        finally:

            db.close()

    # GET request
    return render_template(
        "forgot_password.html",
        reset_mode=False
    )


#SignUp
@app.route("/signup", methods=["GET","POST"])
def signup():
    db = SessionLocal()

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        existing_user = db.query(models.User).filter_by(email=email).first()
        if existing_user:
            return"User Already Exists"

        user = models.User(email=email, password=password)
        db.add(user)
        db.commit()

        return redirect("/login")

    return render_template("signup.html")

#Login
@app.route("/login", methods=["GET", "POST"])
def login():

    db = SessionLocal()

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = db.query(models.User).filter_by(
            email=email
        ).first()

        # User does not exist
        if not user:

            db.close()

            return render_template(
                "login.html",
                error="You are not signed up yet. Please create an account first."
            )

        # Wrong password
        if user.password != password:

            db.close()

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        # Login successful
        session["user"] = user.email

        db.close()

        return redirect("/dashboard")

    db.close()

    return render_template("login.html")


#Dashboard
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():

    if "user" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":

        user_goal = request.form.get("role")
        resume_text = request.form.get("resume")

        file = request.files.get("file")

        print("================================")
        print("Dashboard POST received")
        print("User Goal:", user_goal)
        print("File:", file.filename if file else "No file")
        print("================================")

        # -----------------------------
        # FILE HANDLING
        # -----------------------------

        if file and file.filename != "":

            # PDF
            if file.filename.lower().endswith(".pdf"):

                try:
                    pdf_reader = PyPDF2.PdfReader(file)

                    text = ""

                    for page in pdf_reader.pages:
                        text += page.extract_text() or ""

                    resume_text = text

                    print("PDF text extracted")
                    print("Text length:", len(resume_text))

                except Exception as e:

                    print("PDF ERROR:", e)

                    result = {
                        "error": f"PDF error: {str(e)}"
                    }

            # DOCX
            elif file.filename.lower().endswith(".docx"):

                try:
                    doc = docx.Document(file)

                    text = ""

                    for para in doc.paragraphs:
                        text += para.text + "\n"

                    resume_text = text

                    print("DOCX text extracted")
                    print("Text length:", len(resume_text))

                except Exception as e:

                    print("DOCX ERROR:", e)

                    result = {
                        "error": f"DOCX error: {str(e)}"
                    }

            else:

                result = {
                    "error": "Only PDF and DOCX files are supported."
                }

        # -----------------------------
        # VALIDATE INPUT
        # -----------------------------

        if not user_goal:

            result = {
                "error": "Please select a career role."
            }

        elif not resume_text:

            result = {
                "error": "Please upload a resume or enter resume text."
            }

        # -----------------------------
        # AI ANALYSIS
        # -----------------------------

        if user_goal and resume_text:

            try:

                print("Sending resume to AI...")
                print("Goal:", user_goal)
                print("Resume length:", len(resume_text))

                result = analyze_resume(
                    resume_text,
                    user_goal
                )

                print("AI RESULT:")
                print(result)

                # -----------------------------
                # SAVE REPORT TO DATABASE
                # -----------------------------

                db = SessionLocal()

                user = db.query(models.User).filter_by(
                    email=session["user"]
                ).first()

                if not user:
                    db.close()

                    result = {
                        "error": "User not found."
                    }

                else:

                    report = models.Reports(
                        user_id=user.id,
                        resume_text=resume_text,
                        result=json.dumps(result)
                    )

                    db.add(report)
                    db.commit()

                    print("Report saved successfully!")
                    print("Report ID:", report.id)

                    db.close()

            except Exception as e:

                print("AI/DATABASE ERROR:")
                print(e)

                result = {
                    "error": f"AI error: {str(e)}"
                }

        return render_template(
            "dashboard.html",
            user=session["user"],
            result=result
        )

    return render_template(
        "dashboard.html",
        user=session["user"],
        result=result
    )



#History
@app.route("/history")
def history():

    if "user" not in session:
        return redirect("/login")

    db = SessionLocal()

    user = db.query(models.User).filter_by(
        email=session["user"]
    ).first()

    if not user:
        db.close()
        return redirect("/login")

    reports = db.query(models.Reports).filter_by(
        user_id=user.id
    ).all()

    passed_report = []

    for r in reports:

        try:
            passed_result = json.loads(r.result)

        except Exception:
            passed_result = {
                "error": "Could not read report result."
            }

        passed_report.append({
            "resume": r.resume_text,
            "result": passed_result
        })

    db.close()

    return render_template(
        "history.html",
        reports=passed_report
    )



#Logout
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

if __name__ == "__main__":
    app.run(debug=True)