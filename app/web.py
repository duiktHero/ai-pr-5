from __future__ import annotations

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user

from app.config import Settings
from app.database import init_database
from app.repository import Repository


def create_app(settings: Settings) -> Flask:
    init_database(settings.database_url)
    repository = Repository(settings.encryption_key)

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = settings.web_secret_key

    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str):
        return repository.get_web_user(int(user_id))

    @app.context_processor
    def inject_defaults() -> dict[str, str]:
        return {"bar_name": settings.shop_name}

    @app.get("/")
    def index():
        return render_template("index.html", web_url=settings.webapp_url or settings.local_web_url)

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.route("/form", methods=["GET", "POST"])
    def greeting_form():
        greeting = None
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if name:
                greeting = f"Вітаємо, {name}! Приємного користування сервісом {settings.shop_name}."
        return render_template("form.html", greeting=greeting)

    @app.route("/tasks", methods=["GET", "POST"])
    def tasks():
        if request.method == "POST":
            if not current_user.is_authenticated:
                flash("Для керування завданнями потрібно увійти.", "warning")
                return redirect(url_for("login"))
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            if not title or not description:
                flash("Заповніть назву й опис завдання.", "danger")
            else:
                repository.create_task(title=title, description=description, created_by=current_user.id)
                flash("Завдання додано.", "success")
            return redirect(url_for("tasks"))
        return render_template("tasks.html", tasks=repository.list_tasks())

    @app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_task(task_id: int):
        task = repository.get_task(task_id)
        if task is None:
            flash("Завдання не знайдено.", "danger")
            return redirect(url_for("tasks"))
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            if not title or not description:
                flash("Заповніть назву й опис завдання.", "danger")
            else:
                repository.update_task(task_id, title, description)
                flash("Завдання оновлено.", "success")
                return redirect(url_for("tasks"))
        return render_template("edit_task.html", task=task)

    @app.post("/tasks/<int:task_id>/delete")
    @login_required
    def delete_task(task_id: int):
        if repository.delete_task(task_id):
            flash("Завдання видалено.", "success")
        else:
            flash("Завдання не знайдено.", "danger")
        return redirect(url_for("tasks"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("tasks"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "").strip()
            if not username or not password:
                flash("Вкажіть логін і пароль.", "danger")
            else:
                created, user = repository.create_web_user(username, password)
                if not created:
                    flash("Користувач з таким логіном вже існує.", "warning")
                else:
                    login_user(user)
                    flash("Реєстрацію виконано.", "success")
                    return redirect(url_for("tasks"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("tasks"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "").strip()
            user = repository.authenticate_web_user(username, password)
            if user is None:
                flash("Невірний логін або пароль.", "danger")
            else:
                login_user(user)
                flash("Вхід виконано.", "success")
                return redirect(url_for("tasks"))
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        flash("Ви вийшли з системи.", "info")
        return redirect(url_for("index"))

    @app.get("/api/tasks")
    def api_list_tasks():
        return jsonify([task.to_dict() for task in repository.list_tasks()])

    @app.post("/api/tasks")
    @login_required
    def api_create_task():
        payload = request.get_json(silent=True) or {}
        title = str(payload.get("title", "")).strip()
        description = str(payload.get("description", "")).strip()
        if not title or not description:
            return jsonify({"error": "title and description are required"}), 400
        task = repository.create_task(title, description, current_user.id)
        return jsonify(task.to_dict()), 201

    @app.put("/api/tasks/<int:task_id>")
    @login_required
    def api_update_task(task_id: int):
        payload = request.get_json(silent=True) or {}
        title = str(payload.get("title", "")).strip()
        description = str(payload.get("description", "")).strip()
        if not title or not description:
            return jsonify({"error": "title and description are required"}), 400
        task = repository.update_task(task_id, title, description)
        if task is None:
            return jsonify({"error": "task not found"}), 404
        return jsonify(task.to_dict())

    @app.delete("/api/tasks/<int:task_id>")
    @login_required
    def api_delete_task(task_id: int):
        if not repository.delete_task(task_id):
            return jsonify({"error": "task not found"}), 404
        return jsonify({"status": "deleted"})

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app