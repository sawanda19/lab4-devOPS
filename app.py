"""
Веб-інтерфейс для генетичного алгоритму розкладу
Flask-сервер — демонстрація портів та мережі у Docker

Лабораторна робота №3: Docker та Linux CLI
Автор: Акімов Андрій, група АІ-231
"""

from flask import Flask, jsonify
import os
import threading
import json
from datetime import datetime

app = Flask(__name__)

# Підключення до Redis (якщо доступний)
redis_client = None
try:
    import redis
    redis_host = os.environ.get("REDIS_HOST", "localhost")
    redis_port = int(os.environ.get("REDIS_PORT", 6379))
    redis_client = redis.Redis(host=redis_host, port=redis_port, decode_responses=True, socket_connect_timeout=2)
    redis_client.ping()
    print(f"✅ Redis підключено: {redis_host}:{redis_port}")
except Exception as e:
    print(f"⚠️  Redis недоступний, працюємо без кешу: {e}")
    redis_client = None

_memory_store = {"status": "idle", "message": "Сервер запущено. Надішліть POST /run для старту."}

def get_state():
    if redis_client:
        try:
            data = redis_client.get("last_result")
            return json.loads(data) if data else _memory_store
        except Exception:
            pass
    return _memory_store

def set_state(data):
    global _memory_store
    _memory_store = data
    if redis_client:
        try:
            redis_client.set("last_result", json.dumps(data, ensure_ascii=False))
        except Exception:
            pass

@app.route("/")
def index():
    return jsonify({
        "app": "Генетичний алгоритм — Розклад занять",
        "author": "Акімов Андрій, група АІ-231",
        "redis": "підключено" if redis_client else "не підключено",
        "endpoints": {
            "GET  /":       "Інформація про сервер",
            "GET  /health": "Перевірка роботи сервера",
            "GET  /status": "Статус останнього запуску",
            "POST /run":    "Запустити оптимізацію",
        },
        "env": {
            "POPULATION_SIZE": os.environ.get("POPULATION_SIZE", "100"),
            "MAX_ITERATIONS":  os.environ.get("MAX_ITERATIONS", "1000"),
            "MUTATION_RATE":   os.environ.get("MUTATION_RATE", "0.1"),
            "APP_MODE":        os.environ.get("APP_MODE", "production"),
            "REDIS_HOST":      os.environ.get("REDIS_HOST", "localhost"),
        }
    })

@app.route("/health")
def health():
    return jsonify({"status": "ok", "time": datetime.now().isoformat(),
                    "redis": "ok" if redis_client else "unavailable"})

@app.route("/status")
def status():
    return jsonify(get_state())

@app.route("/run", methods=["POST"])
def run_optimization():
    set_state({"status": "running", "message": "Оптимізація запущена..."})

    def background_task():
        try:
            import sys
            sys.path.insert(0, "/app")
            from main import ScheduleData, ScheduleOptimizer
            data = ScheduleData()
            optimizer = ScheduleOptimizer(data)
            optimizer.max_iterations = 50
            best = optimizer.optimize()
            set_state({
                "status": "done",
                "conflicts": optimizer.check_conflicts(best),
                "generations": len(optimizer.history),
                "best_score": float(optimizer.objective_function(best)),
                "population_size": optimizer.population_size,
                "time": datetime.now().isoformat(),
            })
        except Exception as e:
            set_state({"status": "error", "message": str(e)})

    thread = threading.Thread(target=background_task)
    thread.daemon = True
    thread.start()
    return jsonify({"status": "started", "message": "Перевірте GET /status для результату"})

if __name__ == "__main__":
    port  = int(os.environ.get("PORT", 5000))
    host  = os.environ.get("HOST", "0.0.0.0")
    debug = os.environ.get("APP_MODE", "production") == "development"
    print(f"🌐 Сервер запущено: http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)
