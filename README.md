# Task Management API

A Django REST API for registering users and managing personal tasks. Users must authenticate with a DRF token, and can only access their own tasks.

## Setup

From the project folder, create and activate a virtual environment, then install the dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set a local secret key and enable debug mode in PowerShell. The settings also read `SECRET_KEY` or `DJANGO_SECRET_KEY` from a `.env` file in the project folder or its parent folder:

```powershell
$env:DJANGO_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(50))")
$env:DJANGO_DEBUG = "true"
```

If you use a `.env` file instead, add `SECRET_KEY=<your-generated-secret>` to it. Keep the file out of Git.

Initialize the database and run the development server:

```powershell
python manage.py migrate
python manage.py runserver
```

## API routes

| Method | Route | Description |
| --- | --- | --- |
| `POST` | `/api/register/` | Register with a username and password |
| `POST` | `/api/login/` | Get an authentication token |
| `GET`, `POST` | `/api/tasks/` | List your tasks or create one |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/tasks/<task_id>/` | Retrieve, update, or delete one of your tasks |

`GET /api/tasks/?status=pending` filters by status; tasks are returned ordered by due date.

Send the returned token with task requests as `Authorization: Token <token>`. Task status can be `pending`, `in_progress`, or `completed`. Example requests are in [`api_docs/project.http`](api_docs/project.http).


## Running the tests

```powershell
python manage.py test
```

The suite covers registration, login, authentication enforcement, task CRUD, validation, status filtering and per-user isolation.
