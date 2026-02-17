# Step 1 — Spin up Taiga locally

```
git clone https://github.com/taigaio/taiga-docker.git
cd taiga-docker
```

- Edit .env file (already there):

```
TAIGA_SCHEME=http
TAIGA_DOMAIN=localhost:9000
SUBPATH=""
WEBSOCKETS_SCHEME=ws

SECRET_KEY="local-test-secret-key-change-never"

POSTGRES_USER=taiga
POSTGRES_PASSWORD=taiga

EMAIL_BACKEND=console
EMAIL_HOST=localhost
EMAIL_PORT=587
EMAIL_HOST_USER=""
EMAIL_HOST_PASSWORD=""
EMAIL_DEFAULT_FROM=test@local.com
EMAIL_USE_TLS=False
EMAIL_USE_SSL=False

RABBITMQ_USER=taiga
RABBITMQ_PASS=taiga
RABBITMQ_VHOST=taiga
RABBITMQ_ERLANG_COOKIE=local-test-cookie

ATTACHMENTS_MAX_AGE=360

ENABLE_TELEMETRY=False
```

- Start everything
```
docker compose up -d
```

# Create superuser
```
docker compose -f docker-compose.yml -f docker-compose-inits.yml run --rm taiga-manage createsuperuser
# → username: admin | email: admin@admin.com | password: admin123
```



Taiga will be live at **http://localhost:9000** after ~1-2 min.

Then manually:
1. Login → create a **Project** (e.g. "my-project")
2. Note the project **slug** from the URL: `http://localhost:9000/project/my-project/...`


# Step 2 — Run & test
```
uv sync
uv run main.py
```

# Example curl

## Simple issue, no screenshot
```
curl -X POST http://localhost:5001/create-taiga-task \
  -F "project_slug=my-project" \
  -F "title=Login button not working" \
  -F "description=User clicks login and nothing happens on Safari" \
  -F "user_email=john@company.com" \
  -F "priority=high" \
  -F "tag=bug" \
  -F "team=frontend"
```
## With screenshot

```
curl -X POST http://localhost:5001/create-taiga-task \
  -F "project_slug=my-project" \
  -F "title=Payment fails on checkout" \
  -F "description=Stripe returns 402 on prod" \
  -F "user_email=jane@company.com" \
  -F "priority=high" \
  -F "tag=billing" \
  -F "team=backend" \
  -F "screenshot=@/path/to/screenshot.png"
```

Or hit **http://localhost:5001/docs** for the Swagger UI.

## How it flows
```
Your FastAPI  →  POST /api/v1/auth        (get token)
             →  GET  /api/v1/priorities   (resolve "high" → id)
             →  POST /api/v1/issues       (create issue with tags + description)
             →  POST /api/v1/issues/attachments  (upload screenshot)
```

# Taiga close the issue and receive webhook

## Taiga's webhook payload structure

```json
{
  'action': 'change',
  'type': 'issue',
  'by': {
    'id': 5,
    'permalink': 'http://localhost:9000/profile/admin',
    'username': 'admin',
    'full_name': 'admin',
    'photo': None,
    'gravatar_id': '64e1b8d34f425d19e1ee2ea7236d3028'
  },
  'date': '2026-02-17T13:48:05.187Z',
  'data': {
    'custom_attributes_values': {
      
    },
    'id': 2,
    'ref': 2,
    'created_date': '2026-02-17T13:10:39.916Z',
    'modified_date': '2026-02-17T13:48:05.168Z',
    'finished_date': '2026-02-17T13:48:05.169Z',
    'due_date': None,
    'due_date_reason': '',
    'subject': 'Payment fails on checkout',
    'external_reference': None,
    'watchers': [
      
    ],
    'description': 'Stripe returns 402 on prod\n\n---\n**Reported by:** jane@company.com',
    'tags': [
      'billing',
      'backend',
      'reported-by:jane@company.com'
    ],
    'permalink': 'http://localhost:9000/project/my-project/issue/2',
    'project': {
      'id': 1,
      'permalink': 'http://localhost:9000/project/my-project',
      'name': 'my-project',
      'logo_big_url': None
    },
    'milestone': None,
    'owner': {
      'id': 5,
      'permalink': 'http://localhost:9000/profile/admin',
      'username': 'admin',
      'full_name': 'admin',
      'photo': None,
      'gravatar_id': '64e1b8d34f425d19e1ee2ea7236d3028'
    },
    'assigned_to': None,
    'status': {
      'id': 4,
      'name': 'Closed',
      'slug': 'closed',
      'color': '#A8E440',
      'is_closed': True
    },
    'type': {
      'id': 1,
      'name': 'Bug',
      'color': '#E44057'
    },
    'priority': {
      'id': 3,
      'name': 'High',
      'color': '#E47C40'
    },
    'severity': {
      'id': 1,
      'name': 'Wishlist',
      'color': '#70728F'
    },
    'promoted_to': [
      
    ]
  },
  'change': {
    'comment': '',
    'comment_html': '',
    'delete_comment_date': None,
    'comment_versions': None,
    'edit_comment_date': None,
    'diff': {
      'status': {
        'from': 'New',
        'to': 'Closed'
      }
    }
  }
}

```

## setup

>Go to: Project Settings → Integrations → Webhooks → Add webhook

- Name: anything
- URL: http://your-backend:8000/taiga-webhook
- Secret: some string (for signature verification)

**In Case of Localhost, use ngrok to expose your local server to the internet.**

- ngrok http 5001
- copy the https://xxxx.ngrok.io URL
- set in Taiga: https://xxxx.ngrok.io/taiga-webhook