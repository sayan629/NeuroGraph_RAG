# Windows development setup

## Prerequisites and local tools

Use PowerShell, Node 24 LTS, Python 3.12, and Docker Desktop with WSL 2 and its Linux engine. Check the tools and engine first.

```powershell
Set-Location D:\NeuroGraph-RAG
node --version
py -3.12 --version
docker version
docker compose version
```

If the Linux server is unavailable, start Docker Desktop and repeat `docker version` until both Client and Server are listed. Allocate enough memory for the Compose service limits and Docker overhead. Move the Docker Desktop disk image through its settings if image and volume data must reside on D:.

Use pnpm 11.25.0 and uv 0.13.10. If they are unavailable, the following installs them in the ignored D: workspace directory. Set up these cache paths for fresh terminals as needed.

```powershell
$repo = (Get-Location).Path
$env:TEMP = Join-Path $repo '.local\tmp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
$env:npm_config_cache = Join-Path $repo '.local\npm-cache'
$env:PIP_CACHE_DIR = Join-Path $repo '.local\pip-cache'
$env:UV_CACHE_DIR = Join-Path $repo '.local\uv-cache'
$env:UV_PYTHON_DOWNLOADS = 'never'
$env:NEXT_TELEMETRY_DISABLED = '1'

if (!(Get-Command pnpm -ErrorAction SilentlyContinue)) {
    npm install --prefix .local/tools pnpm@11.25.0
    $env:Path = "$(Join-Path $repo '.local\tools\node_modules\.bin');$env:Path"
}
if (!(Get-Command uv -ErrorAction SilentlyContinue)) {
    py -3.12 -m pip install --target .local/uv uv==0.13.10
    $uvExe = Get-ChildItem .local/uv -Recurse -Filter uv.exe | Select-Object -First 1
    $env:Path = "$($uvExe.DirectoryName);$env:Path"
}
pnpm --version
uv --version
```

## Start the stack

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\scripts\start-infrastructure.ps1
uv sync --project apps/api --locked --python 3.12
pnpm install --frozen-lockfile
```

Keep `.env` local. The included credentials are development placeholders and must match the URLs. For Compose's container API profile, use URL-safe local PostgreSQL and Redis passwords. For host launches, update both the mapped port and the corresponding connection URL when remapping services. PostgreSQL and Neo4j initial passwords are applied when their named volumes are created. Existing databases need credentials updated through their native administration tools.

In one PowerShell terminal at the root, start FastAPI. In another, start the Next.js page.

```powershell
uv run --project apps/api --locked uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

```powershell
pnpm dev:web
```

For direct Python commands, activate the project virtual environment with `. .\apps\api\.venv\Scripts\Activate.ps1`. If PowerShell blocks activation scripts, invoke `apps/api/.venv/Scripts/python.exe` directly or use `uv run`. The web application reads root environment configuration at build/start. Change `NEXT_PUBLIC_API_URL` and rebuild a production web bundle when deploying it against another API URL. Keep provider secrets in backend-only settings.

## Docker profiles and shutdown

```powershell
# Alternative to running the API on Windows directly. Stop the host API first.
docker compose --profile container-api up -d --build --wait

# Optional experiment tracking.
.\scripts\start-infrastructure.ps1 -Tracking

docker compose --profile "*" ps
docker compose logs --tail 50 qdrant neo4j redis postgres
docker compose --profile "*" down
```

The last command keeps the named volumes. The optional MLflow UI defaults to [localhost port 5000](http://127.0.0.1:5000). The container API defaults to 8000. When testing it alongside the host API, set `$env:API_PORT = '8001'` before starting that profile and use the matching health URL.

## Validation and optional extras

```powershell
pnpm lint:web
pnpm format:check
pnpm typecheck:web
pnpm build:web

Push-Location apps/api
uv run --locked ruff check app tests ../../infrastructure/migrations ../../tests/integration
uv run --locked ruff format --check app tests ../../infrastructure/migrations ../../tests/integration
uv run --locked mypy app
uv run --locked pytest
Pop-Location

# Requires a running API and all four databases.
apps/api/.venv/Scripts/python.exe -m pytest -c apps/api/pyproject.toml tests/integration
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini current
```

Choose optional extras explicitly. The default sync does not install PyTorch, model packages or MLflow.

```powershell
uv sync --project apps/api --locked --extra tracking
# When a later experiment needs the ML stack and device compatibility has been checked:
uv sync --project apps/api --locked --extra research
```

Activation, package installation and build output stay in the workspace or configured D: caches. Confirm accelerator support and storage before installing the research extra. The project does not download models during install or startup. [Health API](../api/health_endpoints.md) · [Validation report](phase_3_validation.md)
