from flask import Flask
from flask_pymongo import PyMongo
from flask_login import LoginManager

# 建立全域的 mongo & login_manager 物件，給其他檔案共用
mongo = PyMongo()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-key"
    app.config["MONGO_URI"] = "mongodb://localhost:27017/energy_monitor"

    # 把 app 綁到 mongo / login_manager
    mongo.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"   #這什麼

    # 在這裡註冊 blueprint（避免環狀匯入）
    from app.routes.auth import bp as auth_bp
    from app.routes.dashboard import bp as dashboard_bp
    from app.routes.users import bp as users_bp
    from app.routes.home import bp as home_bp
    from app.routes.tasks import bp as tasks_bp
    from app.routes.devices import bp as devices_bp
    from app.routes.api_ups import bp as api_ups_bp
    from app.routes.alarms import bp as alarms_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(api_ups_bp)
    app.register_blueprint(alarms_bp)
    print("✅ create_app loaded, blueprints registered")

    return app
