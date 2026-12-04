# Task Manager API

FastAPI backend using Supabase Auth and PostgreSQL. Project and task data is protected by Row Level Security (RLS).

## Setup

1. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1

2. Install dependencies:
   pip install -r requirements.txt

3. Copy .env.example to .env, then fill in your Supabase project URL and publishable key.
   Never commit .env or use a service_role / secret key in this app.

4. Run the API:
   uvicorn app.main:app --reload
   
5. Open the interactive API docs at http://127.0.0.1:8000/docs.
Authentication
- POST /auth/signup creates an account.
- POST /auth/login returns an access token.
- For protected endpoints, click Authorize in /docs and enter the login access token.
Email confirmation may be required before login, depending on Supabase Auth settings.

Endpoints
Method	Path	Purpose
GET	/health	Check Supabase Auth service availability
POST	/auth/signup	Sign up
POST	/auth/login	Log in
POST	/projects	Create a project
GET	/projects	List your projects
GET	/projects/{project_id}	Get one project
PUT	/projects/{project_id}	Update a project
DELETE	/projects/{project_id}	Delete a project
POST	/tasks	Create a task
GET	/projects/{project_id}/tasks	List a project's tasks
GET	/tasks/{task_id}	Get one task
PUT	/tasks/{task_id}	Update a task
DELETE	/tasks/{task_id}	Delete a task


Task statuses: todo, in_progress, done. Deleting a project also deletes its tasks.