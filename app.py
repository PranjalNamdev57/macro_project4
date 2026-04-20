"""
Study Planner — Flask Application Entry Point
"""

from datetime import datetime
from flask import Flask, redirect, url_for
from config import Config
from routes.auth_routes import auth_bp
from routes.task_routes import task_bp
from routes.goal_routes import goal_bp
from routes.session_routes import session_bp
from routes.analytics_routes import analytics_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = Config.SECRET_KEY

    # Custom Jinja2 filter for date formatting (SQLite stores dates as strings)
    @app.template_filter('format_date')
    def format_date(value, fmt='%b %d, %Y'):
        if not value:
            return ''
        if isinstance(value, str):
            for parse_fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
                try:
                    value = datetime.strptime(value, parse_fmt)
                    break
                except ValueError:
                    continue
        if isinstance(value, datetime):
            return value.strftime(fmt)
        return str(value)

    @app.context_processor
    def inject_time_helpers():
        def format_time_label(hour):
            if hour == 12: return "12 PM"
            if hour > 12: return f"{hour - 12} PM"
            return f"{hour} AM"
        return dict(format_time_label=format_time_label)

    from routes.schedule_routes import schedule_bp

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(goal_bp)
    app.register_blueprint(session_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(schedule_bp)

    # Root redirect
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    return app


if __name__ == '__main__':
    app = create_app()
    print("\n  Study Planner running at http://localhost:5000\n")
    app.run(debug=True, port=5000)
