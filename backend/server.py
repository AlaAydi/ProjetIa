"""Serveur HTTP en Python pur (bibliothèque standard http.server) pour Operation Blackout."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

from neocity.city import display_city, generate_city
from neocity.constants import MAX_ENERGY
from neocity.energy import compare_energy_vs_unlimited, run_energy_search
from neocity.events import handle_unexpected_event
from neocity.graph_exercise import get_full_graph_exercise
from neocity.search import run_search, run_search_battle
from neocity.simulation import run_final_simulation
from neocity.theory import get_theory_content
from neocity.utility import compare_victim_strategies


ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


class NeoCityHandler(BaseHTTPRequestHandler):
    """Gestionnaire HTTP JSON + statique en Python pur."""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # Logs silencieux sauf erreurs explicites

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/api/health":
                self._send_json({"status": "ok", "backend": "python-stdlib-http"})
                return

            if path == "/api/city":
                seed = int(qs.get("seed", ["12345"])[0])
                mode = qs.get("mode", ["dangerous_city"])[0]
                env = generate_city(seed=seed, mode=mode)
                self._send_json(env)
                return

            if path == "/api/city/matplotlib.png":
                seed = int(qs.get("seed", ["12345"])[0])
                mode = qs.get("mode", ["dangerous_city"])[0]
                env = generate_city(seed=seed, mode=mode)
                png = display_city(env)
                self._send_bytes(png, "image/png")
                return

            if path == "/api/simulation/final":
                seed = int(qs.get("seed", ["12345"])[0])
                data = run_final_simulation(seed=seed)
                self._send_json(data)
                return

            if path == "/api/theory":
                data = {
                    "theory": get_theory_content(),
                    "graph_exercise": get_full_graph_exercise(),
                }
                self._send_json(data)
                return

            # Fallback : servir les fichiers statiques du build React si présents
            if not path.startswith("/api/"):
                self._serve_static(path)
                return

            self._send_json({"error": f"Endpoint introuvable : {path}"}, status=404)
        except Exception as exc:  # noqa: BLE001
            self._send_json({"error": str(exc)}, status=400)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/search":
                env = body.get("env") or generate_city(
                    seed=int(body.get("seed", 12345)),
                    mode=body.get("mode", "dangerous_city"),
                )
                algo = body.get("algorithm", "A*")
                heuristic = body.get("heuristic", "manhattan")
                energy_constrained = bool(body.get("energy_constrained", False))
                initial_energy = int(body.get("initial_energy", MAX_ENERGY))
                start = tuple(body["start"]) if body.get("start") else None
                goal = tuple(body["goal"]) if body.get("goal") else None

                if energy_constrained and algo.upper() in ("UCS", "A*", "ASTAR"):
                    res = run_energy_search(
                        env,
                        algorithm=algo,
                        start=start,  # type: ignore[arg-type]
                        goal=goal,    # type: ignore[arg-type]
                        initial_energy=initial_energy,
                        heuristic_name=heuristic,
                        record_frames=True,
                    )
                else:
                    res = run_search(
                        env,
                        algorithm=algo,
                        start=start,  # type: ignore[arg-type]
                        goal=goal,    # type: ignore[arg-type]
                        heuristic_name=heuristic,
                        record_frames=True,
                    )
                self._send_json(res)
                return

            if path == "/api/search/battle":
                env = body.get("env") or generate_city(
                    seed=int(body.get("seed", 12345)),
                    mode=body.get("mode", "dangerous_city"),
                )
                goal = tuple(body["goal"]) if body.get("goal") else None
                start = tuple(body["start"]) if body.get("start") else None
                initial_energy = int(body.get("initial_energy", MAX_ENERGY))

                battle = run_search_battle(env, goal=goal, start=start)  # type: ignore[arg-type]
                energy_cmp = compare_energy_vs_unlimited(
                    env,
                    goal=goal,   # type: ignore[arg-type]
                    start=start, # type: ignore[arg-type]
                    initial_energy=initial_energy,
                )
                self._send_json({"battle": battle, "energy_comparison": energy_cmp})
                return

            if path == "/api/events/trigger":
                env = body["env"]
                remaining_path = body.get("remaining_path", [])
                goal = body.get("goal") or env["victims"][0]["pos"]
                current_energy = int(body.get("current_energy", MAX_ENERGY))
                event_type = body.get("event_type")
                algorithm = body.get("algorithm", "A*")
                heuristic = body.get("heuristic", "manhattan")
                energy_constrained = bool(body.get("energy_constrained", True))
                target_pos = tuple(body["target_pos"]) if body.get("target_pos") else None

                res = handle_unexpected_event(
                    env=env,
                    remaining_path=remaining_path,
                    goal=goal,
                    current_energy=current_energy,
                    event_type=event_type,
                    algorithm=algorithm,
                    heuristic=heuristic,
                    energy_constrained=energy_constrained,
                    target_pos=target_pos,  # type: ignore[arg-type]
                )
                self._send_json(res)
                return

            if path == "/api/utility/compare":
                env = body.get("env") or generate_city(
                    seed=int(body.get("seed", 12345)),
                    mode=body.get("mode", "blackout"),
                )
                available_energy = int(body.get("available_energy", MAX_ENERGY))
                alpha = float(body.get("alpha", 0.25))
                beta = float(body.get("beta", 10.0))
                res = compare_victim_strategies(
                    env,
                    available_energy=available_energy,
                    alpha=alpha,
                    beta=beta,
                )
                self._send_json(res)
                return

            if path == "/api/city/matplotlib":
                env = body.get("env") or generate_city(
                    seed=int(body.get("seed", 12345)),
                    mode=body.get("mode", "dangerous_city"),
                )
                png = display_city(
                    env,
                    path=body.get("path"),
                    explored=body.get("explored"),
                    title=body.get("title"),
                )
                encoded = base64.b64encode(png).decode("ascii")
                self._send_json({"image_base64": encoded})
                return

            self._send_json({"error": f"Endpoint POST introuvable : {path}"}, status=404)
        except Exception as exc:  # noqa: BLE001
            self._send_json({"error": str(exc)}, status=400)

    def _serve_static(self, req_path: str) -> None:
        if not FRONTEND_DIST.exists():
            self._send_json({
                "message": "Serveur Python NeoCity actif. Lancez le frontend Vite ou exécutez 'npm run build'.",
                "endpoints": [
                    "GET /api/health",
                    "GET /api/city?seed=12345&mode=dangerous_city",
                    "POST /api/search",
                    "POST /api/search/battle",
                    "POST /api/events/trigger",
                    "POST /api/utility/compare",
                    "GET /api/simulation/final?seed=12345",
                    "GET /api/theory",
                ],
            })
            return

        rel = req_path.lstrip("/") or "index.html"
        target = (FRONTEND_DIST / rel).resolve()
        if not str(target).startswith(str(FRONTEND_DIST.resolve())) or not target.is_file():
            target = FRONTEND_DIST / "index.html"

        mime, _ = mimetypes.guess_type(str(target))
        self._send_bytes(target.read_bytes(), mime or "application/octet-stream")


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), NeoCityHandler)
    print(f"[Operation Blackout] Serveur Python pur démarré sur http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur.")
    finally:
        server.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    run_server(port=port)
