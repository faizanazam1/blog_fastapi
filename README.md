# Blog FastAPI

A small blog built with FastAPI and SQLite, with user accounts, posts, reposts, comments and avatars.

## Requirements

- Python 3.11 or newer. uv uses 3.15, pinned in `.python-version`.
- [uv](https://docs.astral.sh/uv/) (recommended; it installs Python 3.15 for you if it is missing), or pip with Python 3.11 or newer already installed. For pip, see [Using pip instead of uv](#using-pip-instead-of-uv).

## Setup

Run these commands from the project root.

1. Install dependencies

   ```bash
   uv sync
   ```

2. Create your environment file

   ```bash
   cp .env.example .env
   ```

   Generate a secret key and set it as `SECRET_KEY` in `.env`:

   ```bash
   uv run python -c "import secrets; print(secrets.token_hex(32))"
   ```

   | Variable | Default | Description |
   | --- | --- | --- |
   | `SECRET_KEY` | none (required) | Signs login tokens. The app will not start without it. |
   | `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | How long a login lasts, in minutes. |

3. Create the owner account

   ```bash
   uv run python create_admin.py
   ```

   You will be asked for a username, email and password (at least 8 characters). Only one owner can exist. The owner can change other users' roles.

## Run

```bash
uv run fastapi dev
```

- Site: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs

The database (`blog.db`) and the `media/` folder are created automatically on first start. To reset the database, stop the server and delete `blog.db`.

## Using pip instead of uv

You need Python 3.11 or newer installed. Run these commands from the project root.

1. Create and activate a virtual environment

   ```bash
   python3 -m venv .venv
   ```

   On Windows, use `py -m venv .venv` instead.

   Activate it:

   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - macOS / Linux: `source .venv/bin/activate`

2. Install dependencies

   ```bash
   pip install -r requirements.txt
   ```

3. Follow steps 2 and 3 of [Setup](#setup), dropping the `uv run` prefix from each command, for example `python create_admin.py`.

4. Run the app

   ```bash
   fastapi dev
   ```

Keep the virtual environment activated whenever you run these commands.

## Updating requirements.txt

`requirements.txt` is generated from `uv.lock`. After adding or changing a dependency with uv, regenerate it:

```bash
uv export --format requirements-txt --no-hashes --no-emit-project --no-header --no-annotate -o requirements.txt
```
