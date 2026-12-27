"""Deployment adapters — dry-run plan first, human approval, audit-friendly.
Free routes first: local, GitHub Pages. Docker/SSH = generated plan files."""
import pathlib
from .safety import safe_join

def deploy_plan(target, workspace, app_name="forwardforge-app"):
    ws = pathlib.Path(workspace)
    if target == "local":
        return {"target": target, "cost": "free", "steps": [
            "python start.py serve", "open http://127.0.0.1:8765"]}
    if target == "github-pages":
        return {"target": target, "cost": "free forever", "steps": [
            "copy index.html to docs/index.html in your repo",
            "push to master (approval required)",
            "Settings -> Pages -> Deploy from branch master /docs",
            "live at https://<you>.github.io/<repo>/"]}
    if target == "docker":
        compose = ("services:\n  app:\n    build: .\n    ports: ['8765:8765']\n"
                   "    environment: ['FORWARDFORGE_FREE=1']\n")
        dockerfile = ("FROM python:3.12-slim\nWORKDIR /app\nCOPY . .\n"
                      "RUN pip install -r requirements.txt\nCMD [\"python\",\"start.py\",\"serve\"]\n")
        safe_join(ws, "Dockerfile").write_text(dockerfile)
        safe_join(ws, "docker-compose.yml").write_text(compose)
        return {"target": target, "cost": "free (your machine/server)",
                "steps": ["docker compose up --build"], "files": ["Dockerfile", "docker-compose.yml"]}
    if target == "ssh":
        return {"target": target, "cost": "your server only", "steps": [
            "rsync -av ./ user@your-server:/srv/app/  (dry-run: add -n first)",
            "ssh user@your-server 'cd /srv/app && python3 start.py serve'"],
            "note": "Plan only — ForwardForge never stores SSH passwords/keys."}
    raise ValueError(f"unknown deploy target {target}")
