# Hack-mas Personal Agent 🎄

A personal agent for **Fly.io Hack-mas 2026**, running on a **Fly.io Sprite**.

- **Live demo:** https://hackmas-personal-agent-camc5.sprites.app/
- **Briefing JSON:** https://hackmas-personal-agent-camc5.sprites.app/api/briefing
- **Health:** https://hackmas-personal-agent-camc5.sprites.app/health

## How it works

The agent (`agent.py`, Python stdlib only, port 8080) asks: *what should I do today?* It reads my GitHub profile, recent repos and assigned issues through a **Sprites GitHub connector** via the gateway (`http://sprite.internal/v1/gateway/github/<connector>/...`).

The GitHub API key/token is **injected by the gateway outside the Sprite** — no secret is stored on the machine, which is exactly the Hack-mas rule.

It then returns a short daily plan based on assigned issues and recent repo activity.

## Deploy

`deploy.py` (run by GitHub Actions) creates/updates the Sprite via the Sprites API, installs `agent.py`, and registers the `http` service. The Sprites token lives only as a GitHub Actions secret.
