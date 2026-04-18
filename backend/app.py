from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from agent import NavigationAgent
import socket
import json

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GRAPH_PATH = os.path.join(BASE_DIR, "graph.json")
RDF_PATH   = os.path.join(BASE_DIR, "..", "knowledge", "campus.rdf")

with open(GRAPH_PATH) as f:
    graph = json.load(f)

agent = NavigationAgent(graph, rdf_path=RDF_PATH)

print("[app.py] NavigationAgent initialized.")

# ─────────────────────────────────────────────
# ❌ BLOCK DIRECT ACCESS (Frontend cannot use)
# ─────────────────────────────────────────────
@app.route("/route")
def route_blocked():
    return jsonify({
        "error": "Direct access not allowed",
        "message": "Please use JADE agents for navigation"
    }), 403
@app.route("/frontend_route")
def frontend_route():
    return jsonify({
        "message": "Request is being handled by JADE. Please check JADE console.",
        "status": "processing"
    })
@app.route("/")
def home():
    return "Flask API is running"
@app.route("/graph")
def get_graph():
    return jsonify(graph)

# ─────────────────────────────────────────────
# ✅ ONLY JADE SHOULD USE THIS
# ─────────────────────────────────────────────
@app.route("/jade-route", methods=["POST"])
def jade_route():
    try:
        data = request.json

        # Connect to JADE (simple socket bridge)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect(("127.0.0.1", 6000))   # SAME PORT as JADE server

        s.send((json.dumps(data) + "\n").encode())

        response = s.recv(10000).decode()
        s.close()

        return jsonify(json.loads(response))

    except Exception as e:
        return jsonify({"error": str(e)})
@app.route("/internal_route")
def internal_route():

    start      = request.args.get("start", "").strip()
    end        = request.args.get("end", "").strip()
    preference = request.args.get("preference", "shortest")

    if not start or not end:
        return jsonify({"error": "Missing parameters"}), 400

    if start not in graph or end not in graph:
        return jsonify({"error": "Invalid location"}), 404

    result = agent.recommend_route(start, end, preference=preference)

    if not result["path"]:
        return jsonify({"error": "No path found"}), 404

    steps = []
    path = result["path"]

    for i in range(len(path)):
        loc_info = agent.get_location_info(path[i])

        step = {
            "step": i,
            "location": path[i],
            "fullName": loc_info.get("fullName", path[i]),
            "type": loc_info.get("type", "Location")
        }

        if i > 0:
            step["edgeWeight"] = graph[path[i-1]][path[i]]

        steps.append(step)

    return jsonify({
        "start": start,
        "end": end,
        "path": path,
        "cost": result["cost"],
        "hops": result["hops"],
        "strategy": result["strategy"],
        "steps": steps
    })


if __name__ == "__main__":
    print("Flask running at http://127.0.0.1:5000")
    app.run(debug=True)