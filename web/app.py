from flask import Flask, jsonify, render_template
from flask_cors import CORS
import docker
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Cliente Docker
client = docker.from_env()


# =========================
# Página principal
# =========================
@app.route('/')
def index():
    return render_template('index.html')


# =========================
# API: lista de contenedores (DATOS REALES)
# =========================
@app.route('/api/containers')
def api_containers():
    try:
        containers = client.containers.list(all=True)
    except Exception as e:
        return jsonify({"error": f"No se pudo conectar con Docker: {str(e)}"}), 500

    resultado = []

    for c in containers:
        imagen = c.image.tags[0] if c.image.tags else "sin_imagen"
        nombre = c.name[1:] if c.name.startswith('/') else c.name

        cpu = 0.0
        ram = 0.0
        uptime = "N/A"

        # Métricas reales SOLO si está en ejecución
        if c.status == "running":
            try:
                stats = c.stats(stream=False)

                # -------- CPU (%)
                cpu_delta = (
                    stats["cpu_stats"]["cpu_usage"]["total_usage"] -
                    stats["precpu_stats"]["cpu_usage"]["total_usage"]
                )
                system_delta = (
                    stats["cpu_stats"]["system_cpu_usage"] -
                    stats["precpu_stats"]["system_cpu_usage"]
                )

                if system_delta > 0 and "percpu_usage" in stats["cpu_stats"]["cpu_usage"]:
                    cpu = (cpu_delta / system_delta) * len(
                        stats["cpu_stats"]["cpu_usage"]["percpu_usage"]
                    ) * 100.0

                # -------- RAM (MB)
                ram = stats["memory_stats"]["usage"] / (1024 * 1024)

                # -------- UPTIME (segundos)
                started_at = c.attrs["State"]["StartedAt"]
                started_dt = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
                uptime = int((datetime.utcnow() - started_dt).total_seconds())

            except Exception:
                pass  # Si falla stats, no rompemos el panel

        resultado.append({
            "id": c.short_id,
            "name": nombre,
            "image": imagen,
            "status": c.status,
            "cpu": round(cpu, 2),
            "ram": round(ram, 2),
            "uptime": uptime
        })

    return jsonify(resultado)


# =========================
# API: detalle de un contenedor
# =========================
@app.route('/api/containers/<cid>')
def api_container_detail(cid):
    try:
        c = client.containers.get(cid)
    except docker.errors.NotFound:
        return jsonify({"error": "Contenedor no encontrado"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    imagen = c.image.tags[0] if c.image.tags else "sin_imagen"

    uptime = "N/A"
    if c.status == "running":
        started_at = c.attrs["State"]["StartedAt"]
        started_dt = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        uptime = int((datetime.utcnow() - started_dt).total_seconds())

    return jsonify({
        "id": c.short_id,
        "name": c.name,
        "image": imagen,
        "status": c.status,
        "uptime": uptime
    })


# =========================
# API: logs
# =========================
@app.route('/api/containers/<cid>/logs')
def api_container_logs(cid):
    try:
        c = client.containers.get(cid)
        logs = c.logs(tail=100).decode("utf-8", errors="ignore")
        return jsonify({
            "id": c.short_id,
            "name": c.name,
            "logs": logs
        })
    except docker.errors.NotFound:
        return jsonify({"error": "Contenedor no encontrado"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =========================
# API: métricas globales reales
# =========================
@app.route('/api/metrics')
def api_metrics():
    try:
        containers = client.containers.list(all=True)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    running = 0
    total_cpu = 0.0
    total_ram = 0.0

    for c in containers:
        if c.status == "running":
            running += 1
            try:
                stats = c.stats(stream=False)

                # CPU
                cpu_delta = (
                    stats["cpu_stats"]["cpu_usage"]["total_usage"] -
                    stats["precpu_stats"]["cpu_usage"]["total_usage"]
                )
                system_delta = (
                    stats["cpu_stats"]["system_cpu_usage"] -
                    stats["precpu_stats"]["system_cpu_usage"]
                )

                if system_delta > 0:
                    total_cpu += (cpu_delta / system_delta) * 100.0

                # RAM
                total_ram += stats["memory_stats"]["usage"] / (1024 * 1024)

            except Exception:
                pass

    return jsonify({
        "running_containers": running,
        "stopped_containers": len([c for c in containers if c.status == "exited"]),
        "paused_containers": len([c for c in containers if c.status == "paused"]),
        "cpu_total": round(total_cpu, 2),
        "ram_total": round(total_ram, 2)
    })


# =========================
# Iniciar servidor
# =========================
if __name__ == '__main__':
    app.run(debug=True)
