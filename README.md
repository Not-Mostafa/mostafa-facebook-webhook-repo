# Mostafa Facebook Webhook Repository

Complete Facebook/Meta webhook project with:

- Python FastAPI webhook receiver
- Local SQLite database
- Raw JSON storage for all webhook payloads
- JSON forwarding to another server database
- Graph API helper endpoints
- React + Node.js GUI dashboard
- Docker Compose setup
- MIT license
- Privacy policy template

## Project Structure

```text
mostafa-facebook-webhook-repo/
├── backend/                  # FastAPI webhook + Graph API tools
│   ├── app/
│   │   ├── main.py
│   │   ├── webhook.py
│   │   ├── graph_api.py
│   │   ├── security.py
│   │   └── database.py
│   ├── Dockerfile
│   └── requirements.txt
├── receiver/                 # Second server that receives forwarded JSON
│   ├── app/receiver_server.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # Node.js React GUI
│   ├── src/App.jsx
│   ├── src/style.css
│   ├── Dockerfile
│   └── package.json
├── examples/                 # Sample webhook JSON payloads
├── docs/privacy-policy-template.md
├── docker-compose.yml
├── .env.example
├── .gitignore
└── LICENSE
```

## 1. Configure Environment

Copy the example env file:

```bash
cp .env.example .env
```

Edit `.env`:

```env
FB_VERIFY_TOKEN=mostafa_verify_token_123
FB_APP_SECRET=replace_with_meta_app_secret
FB_PAGE_ACCESS_TOKEN=replace_with_page_access_token
FB_APP_ACCESS_TOKEN=replace_with_app_access_token
FB_GRAPH_VERSION=v20.0
FORWARD_URL=http://receiver:9000/api/facebook-events
FORWARD_API_KEY=mostafa_forward_secret
DATABASE_PATH=/data/facebook_webhook.db
BACKEND_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

## 2. Run With Docker

```bash
docker compose up --build
```

Services:

```text
Backend API:   http://localhost:8000
Receiver API:  http://localhost:9000
GUI:           http://localhost:3000
```

## 3. Expose Backend to Meta

Meta cannot call `localhost`, so use ngrok:

```bash
ngrok http 8000
```

Then use this callback URL in Meta:

```text
https://YOUR-NGROK-LINK.ngrok-free.app/facebook/webhook
```

Use this verify token:

```text
mostafa_verify_token_123
```

It must match `FB_VERIFY_TOKEN` in `.env`.

## 4. Meta Developer Dashboard Setup

Go to:

```text
Meta Developer Dashboard → Your App → Webhooks
```

Choose the webhook object, usually:

```text
Page
```

Add:

```text
Callback URL: https://YOUR-NGROK-LINK.ngrok-free.app/facebook/webhook
Verify Token: mostafa_verify_token_123
```

After verification, subscribe to fields such as:

```text
feed
messages
messaging_postbacks
messaging_deliveries
messaging_reads
leadgen
mention
ratings
```

The exact fields depend on the app product, app mode, permissions, Page access, and Meta review status.

## 5. Local API Endpoints

### Webhook Verification

```http
GET /facebook/webhook
```

Used by Meta to verify the callback URL.

### Webhook Event Receiver

```http
POST /facebook/webhook
```

Receives Meta webhook JSON, validates signature, saves raw JSON, then forwards it.

### List Local Events

```http
GET /api/events
```

### Get Full Raw JSON Event

```http
GET /api/events/{event_id}
```

### Forward Event Again

```http
POST /api/events/{event_id}/forward-again
```

### Create Test Event

```http
POST /api/test-webhook
```

This creates a local sample event without needing Facebook.

## 6. Graph API Helper Endpoints

These need valid Meta tokens in `.env`.

### Get Pages Connected to User

```http
GET /api/graph/me/accounts
```

### Get Page Details

```http
GET /api/graph/pages/{page_id}
```

### Get Page Feed

```http
GET /api/graph/pages/{page_id}/feed
```

### Subscribe Page to Webhook Fields

```http
POST /api/graph/pages/{page_id}/subscribe?subscribed_fields=feed,messages,leadgen
```

### Get Page Subscriptions

```http
GET /api/graph/pages/{page_id}/subscriptions
```

### Send Page Message

```http
POST /api/graph/messages/send?recipient_psid=USER_PSID&text=Hello
```

## 7. GUI

Open:

```text
http://localhost:3000
```

The GUI can:

- Show webhook events saved locally
- Open full raw JSON
- Create a local test webhook event
- Forward an event again
- Call the Page Feed Graph API helper

## 8. Second Server / Remote Database

The `receiver` service represents another server database.

It receives forwarded JSON here:

```http
POST http://localhost:9000/api/facebook-events
```

It stores data in its own SQLite database.

## 9. Security Notes

- Do not push `.env` to GitHub.
- Always set `FB_APP_SECRET` in production.
- The webhook validates `X-Hub-Signature-256` using the raw request body.
- Use HTTPS for real deployment.
- Use a real privacy policy URL in Meta App settings.

## 10. Privacy Policy

A simple template is included here:

```text
docs/privacy-policy-template.md
```

Publish it as a public HTTPS page before app review.

## 11. Quick Test Without Meta

Run Docker:

```bash
docker compose up --build
```

Create test event:

```bash
curl -X POST http://localhost:8000/api/test-webhook
```

Open GUI:

```text
http://localhost:3000
```

Check receiver database API:

```text
http://localhost:9000/api/facebook-events
```
