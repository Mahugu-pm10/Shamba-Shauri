"""
backend/app.py - Flask application factory and routes for Shamba Shauri,
the AI Agricultural Advisory Agent.
"""

from __future__ import annotations

from datetime import date, datetime
from functools import wraps

from flask import Flask, flash, g, jsonify, redirect, render_template, request, send_file, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import database
from .config import Config
from .engine import chatbot, county_knowledge, crop_knowledge, diagnosis, guidance


def create_app():
    app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
    app.config.from_object(Config)
    database.init_app(app)

    # ------------------------------------------------------------------ #
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.farmer is None:
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.before_request
    def load_logged_in_farmer():
        farmer_id = session.get("farmer_id")
        g.farmer = None
        if farmer_id is not None:
            db = database.get_db()
            g.farmer = db.execute("SELECT * FROM farmers WHERE id = ?", (farmer_id,)).fetchone()

    @app.context_processor
    def inject_globals():
        return {"current_farmer": g.get("farmer"), "crop_labels": crop_knowledge.CROP_LABELS}

    def row_to_assessment(row) -> dict:
        return {
            "id": row["id"],
            "crop": row["crop"],
            "county": row["county"],
            "soil_type": row["soil_type"],
            "soil_condition": row["soil_condition"],
            "rainfall": row["rainfall"],
            "temperature_c": row["temperature_c"],
            "irrigation": row["irrigation"],
            "fertilizer_applied": row["fertilizer_applied"],
            "planting_date": row["planting_date"],
            "symptoms": database.load_symptoms(row["symptoms_json"]),
            "notes": row["notes"] or "",
            "created_at": row["created_at"],
        }

    def build_context(assessment_row) -> dict:
        """Assemble the single analysis bundle the dashboard, chat and report all read from."""
        if assessment_row is None:
            return {"has_assessment": False}

        a = row_to_assessment(assessment_row)
        inputs = {
            **a,
            "planting_date": datetime.strptime(a["planting_date"], "%Y-%m-%d").date(),
        }
        crop = a["crop"]
        diag = diagnosis.diagnose(crop, inputs)
        guide = guidance.compile_guidance(crop, inputs)
        outlook = diagnosis.yield_outlook(inputs, diag)
        county_info = county_knowledge.lookup(a["county"])

        return {
            "has_assessment": True,
            "assessment": a,
            "crop": crop,
            "crop_label": crop_knowledge.CROP_LABELS[crop],
            "county": a["county"],
            "county_info": county_info,
            "diagnosis": diag,
            "guidance": guide,
            "yield_outlook": outlook,
        }

    def latest_assessment_row(farmer_id):
        db = database.get_db()
        return db.execute(
            "SELECT * FROM assessments WHERE farmer_id = ? ORDER BY id DESC LIMIT 1", (farmer_id,)
        ).fetchone()

    # ------------------------------------------------------------------ #
    # Public pages
    # ------------------------------------------------------------------ #
    @app.route("/")
    def landing():
        if g.farmer is not None:
            return redirect(url_for("dashboard"))
        return render_template("landing.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.farmer is not None:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            phone_number = request.form.get("phone_number", "").strip()
            county = request.form.get("county", "").strip()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            errors = []
            if len(full_name) < 2:
                errors.append("Please enter your full name.")
            digits = "".join(ch for ch in phone_number if ch.isdigit())
            if len(digits) < 9:
                errors.append("Please enter a valid phone number.")
            if not county:
                errors.append("Please enter your county.")
            if len(password) < 4:
                errors.append("Password must be at least 4 characters.")
            if password != confirm:
                errors.append("Passwords do not match.")

            if not errors:
                db = database.get_db()
                if db.execute("SELECT id FROM farmers WHERE phone_number = ?", (phone_number,)).fetchone():
                    errors.append(f"Phone number '{phone_number}' is already registered. Please log in instead.")

            if errors:
                for e in errors:
                    flash(e, "error")
                return render_template("register.html", form=request.form, counties=sorted(county_knowledge.COUNTY_NOTES))

            db = database.get_db()
            cur = db.execute(
                "INSERT INTO farmers (full_name, phone_number, county, password_hash, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (full_name, phone_number, county, generate_password_hash(password), database.now_iso()),
            )
            db.commit()
            session.clear()
            session["farmer_id"] = cur.lastrowid
            flash(f"Welcome, {full_name}. Let's assess your first crop.", "success")
            return redirect(url_for("new_assessment"))

        return render_template("register.html", form={}, counties=sorted(county_knowledge.COUNTY_NOTES))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.farmer is not None:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            phone_number = request.form.get("phone_number", "").strip()
            password = request.form.get("password", "")
            db = database.get_db()
            farmer = db.execute("SELECT * FROM farmers WHERE phone_number = ?", (phone_number,)).fetchone()
            if farmer is None or not check_password_hash(farmer["password_hash"], password):
                flash("Incorrect phone number or password.", "error")
                return render_template("login.html", phone_number=phone_number)
            session.clear()
            session["farmer_id"] = farmer["id"]
            return redirect(url_for("dashboard"))
        return render_template("login.html", phone_number="")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("landing"))

    @app.route("/demo-login/<phone_number>")
    def demo_login(phone_number):
        db = database.get_db()
        farmer = db.execute("SELECT * FROM farmers WHERE phone_number = ?", (phone_number,)).fetchone()
        if farmer is None:
            flash("Demo account not found.", "error")
            return redirect(url_for("landing"))
        session.clear()
        session["farmer_id"] = farmer["id"]
        return redirect(url_for("dashboard"))

    # ------------------------------------------------------------------ #
    # Authenticated pages
    # ------------------------------------------------------------------ #
    @app.route("/dashboard")
    @login_required
    def dashboard():
        row = latest_assessment_row(g.farmer["id"])
        ctx = build_context(row)
        return render_template("dashboard.html", ctx=ctx)

    @app.route("/assessment/new", methods=["GET", "POST"])
    @login_required
    def new_assessment():
        if request.method == "POST":
            crop = request.form.get("crop", "")
            county = request.form.get("county", "").strip() or g.farmer["county"]
            soil_type = request.form.get("soil_type", "")
            soil_condition = request.form.get("soil_condition", "")
            rainfall = request.form.get("rainfall", "")
            temperature_raw = request.form.get("temperature_c", "").strip()
            irrigation_val = request.form.get("irrigation", "")
            fertilizer_val = request.form.get("fertilizer_applied", "")
            planting_date_raw = request.form.get("planting_date", "")
            notes = request.form.get("notes", "").strip()[:1000]
            symptoms = set(request.form.getlist("symptoms[]"))

            errors = []
            if crop not in crop_knowledge.CROPS:
                errors.append("Please select a valid crop.")
            if not county:
                errors.append("Please enter the county for this field.")
            valid_soil_types = {k for k, _ in crop_knowledge.SOIL_TYPES}
            if soil_type not in valid_soil_types:
                errors.append("Please select a valid soil type.")
            valid_conditions = {k for k, _ in crop_knowledge.SOIL_CONDITIONS}
            if soil_condition not in valid_conditions:
                errors.append("Please select a valid soil condition.")
            valid_rainfall = {k for k, _ in crop_knowledge.RAINFALL_LEVELS}
            if rainfall not in valid_rainfall:
                errors.append("Please select a valid rainfall level.")
            valid_irrigation = {k for k, _ in crop_knowledge.IRRIGATION_OPTIONS}
            if irrigation_val not in valid_irrigation:
                errors.append("Please select a valid irrigation option.")
            valid_fertilizer = {k for k, _ in crop_knowledge.FERTILIZER_OPTIONS}
            if fertilizer_val not in valid_fertilizer:
                errors.append("Please select a valid fertiliser option.")

            temperature_c = None
            if temperature_raw:
                try:
                    temperature_c = float(temperature_raw)
                    if not (-5 <= temperature_c <= 45):
                        errors.append("Temperature should be between -5 and 45 degrees Celsius.")
                except ValueError:
                    errors.append("Temperature must be a number.")

            planting_dt = None
            if not planting_date_raw:
                errors.append("Please enter the planting date.")
            else:
                try:
                    planting_dt = datetime.strptime(planting_date_raw, "%Y-%m-%d").date()
                    if planting_dt > date.today():
                        errors.append("Planting date cannot be in the future.")
                except ValueError:
                    errors.append("Planting date must be a valid date (YYYY-MM-DD).")

            if crop in crop_knowledge.CROPS:
                valid_symptoms = {k for k, _ in crop_knowledge.SYMPTOM_OPTIONS[crop]}
                symptoms = symptoms & valid_symptoms  # silently drop anything unexpected

            if errors:
                for e in errors:
                    flash(e, "error")
                return render_template(
                    "assessment_form.html", form=request.form, selected_symptoms=symptoms,
                    crops=crop_knowledge.CROPS, crop_labels=crop_knowledge.CROP_LABELS,
                    symptom_options=crop_knowledge.SYMPTOM_OPTIONS, soil_types=crop_knowledge.SOIL_TYPES,
                    soil_conditions=crop_knowledge.SOIL_CONDITIONS, rainfall_levels=crop_knowledge.RAINFALL_LEVELS,
                    irrigation_options=crop_knowledge.IRRIGATION_OPTIONS,
                    fertilizer_options=crop_knowledge.FERTILIZER_OPTIONS,
                    counties=sorted(county_knowledge.COUNTY_NOTES),
                )

            db = database.get_db()
            db.execute(
                "INSERT INTO assessments (farmer_id, crop, county, soil_type, soil_condition, rainfall, "
                "temperature_c, irrigation, fertilizer_applied, planting_date, symptoms_json, notes, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    g.farmer["id"], crop, county, soil_type, soil_condition, rainfall, temperature_c,
                    irrigation_val, fertilizer_val, planting_dt.isoformat(), database.dump_symptoms(symptoms),
                    notes, database.now_iso(),
                ),
            )
            db.commit()
            flash(f"Assessment saved for {crop_knowledge.CROP_LABELS[crop]}.", "success")
            return redirect(url_for("dashboard"))

        return render_template(
            "assessment_form.html", form={"county": g.farmer["county"]}, selected_symptoms=set(),
            crops=crop_knowledge.CROPS, crop_labels=crop_knowledge.CROP_LABELS,
            symptom_options=crop_knowledge.SYMPTOM_OPTIONS, soil_types=crop_knowledge.SOIL_TYPES,
            soil_conditions=crop_knowledge.SOIL_CONDITIONS, rainfall_levels=crop_knowledge.RAINFALL_LEVELS,
            irrigation_options=crop_knowledge.IRRIGATION_OPTIONS, fertilizer_options=crop_knowledge.FERTILIZER_OPTIONS,
            counties=sorted(county_knowledge.COUNTY_NOTES),
        )

    @app.route("/assessment/history")
    @login_required
    def history():
        db = database.get_db()
        rows = db.execute(
            "SELECT * FROM assessments WHERE farmer_id = ? ORDER BY id DESC", (g.farmer["id"],)
        ).fetchall()
        assessments = [row_to_assessment(r) for r in rows]
        return render_template("history.html", assessments=assessments, crop_labels=crop_knowledge.CROP_LABELS)

    @app.route("/assessment/<int:assessment_id>")
    @login_required
    def view_assessment(assessment_id):
        db = database.get_db()
        row = db.execute(
            "SELECT * FROM assessments WHERE id = ? AND farmer_id = ?", (assessment_id, g.farmer["id"])
        ).fetchone()
        if row is None:
            flash("Assessment not found.", "error")
            return redirect(url_for("history"))
        ctx = build_context(row)
        return render_template("dashboard.html", ctx=ctx, viewing_past=True)

    @app.route("/advisor")
    @login_required
    def advisor():
        db = database.get_db()
        chat_history = db.execute(
            "SELECT * FROM chat_messages WHERE farmer_id = ? ORDER BY id", (g.farmer["id"],)
        ).fetchall()
        ctx = build_context(latest_assessment_row(g.farmer["id"]))
        suggestions = chatbot.starter_suggestions(ctx)
        return render_template("advisor.html", history=chat_history, suggestions=suggestions)

    @app.route("/report.pdf")
    @login_required
    def report_pdf():
        from .reports import generate_pdf_report

        ctx = build_context(latest_assessment_row(g.farmer["id"]))
        buf = generate_pdf_report(dict(g.farmer), ctx)
        filename = f"ShambaShauri_Report_{g.farmer['phone_number']}.pdf"
        return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=filename)

    # ------------------------------------------------------------------ #
    # JSON API
    # ------------------------------------------------------------------ #
    @app.route("/api/chat", methods=["POST"])
    @login_required
    def api_chat():
        payload = request.get_json(silent=True) or {}
        message = (payload.get("message") or "").strip()
        if not message:
            return jsonify({"error": "Empty message."}), 400
        if len(message) > 500:
            return jsonify({"error": "Message is too long (500 characters max)."}), 400

        ctx = build_context(latest_assessment_row(g.farmer["id"]))
        result = chatbot.answer(message, ctx)

        db = database.get_db()
        db.execute(
            "INSERT INTO chat_messages (farmer_id, sender, message, created_at) VALUES (?, 'farmer', ?, ?)",
            (g.farmer["id"], message, database.now_iso()),
        )
        db.execute(
            "INSERT INTO chat_messages (farmer_id, sender, message, created_at) VALUES (?, 'advisor', ?, ?)",
            (g.farmer["id"], result["reply"], database.now_iso()),
        )
        db.commit()
        return jsonify(result)

    @app.route("/api/symptom-options/<crop>")
    def api_symptom_options(crop):
        if crop not in crop_knowledge.CROPS:
            return jsonify({"error": "Unknown crop"}), 404
        return jsonify({"options": crop_knowledge.SYMPTOM_OPTIONS[crop]})

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("error.html", code=500, message="Something went wrong on our end."), 500

    return app
