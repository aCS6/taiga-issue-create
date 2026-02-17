import hashlib
import hmac
from fastapi import FastAPI, Request, UploadFile, File, Form
from typing import Optional
from taiga_client import TaigaClient

app = FastAPI()

# Team → tag mapping (you decide the convention)
TEAM_TAGS = {
    "backend": "backend",
    "frontend": "frontend",
    "devops": "devops",
    "product": "product",
}

@app.post("/create-taiga-task")
async def create_task(
    project_slug: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    user_email: str = Form(...),
    priority: str = Form("normal"),          # low / normal / high
    tag: str = Form("bug"),                  # bug / enhancement / billing / interview
    team: str = Form("backend"),             # backend / frontend / devops / product
    screenshot: Optional[UploadFile] = File(None),
):
    client = TaigaClient()
    client.login()

    # Resolve project
    project = client.get_project_by_slug(project_slug)
    project_id = project["id"]

    # Build tags
    tags = [tag, TEAM_TAGS.get(team, team), f"reported-by:{user_email}"]

    # Build description with user email reference
    full_description = f"{description}\n\n---\n**Reported by:** {user_email}"

    # Create the issue
    issue = client.create_issue(
        project_id=project_id,
        subject=title,
        description=full_description,
        priority_name=priority,
        tags=tags,
    )
    issue_id = issue["id"]

    # Attach screenshot if provided
    attachment = None
    if screenshot:
        content = await screenshot.read()
        attachment = client.attach_file_to_issue(
            issue_id=issue_id,
            project_id=project_id,
            filename=screenshot.filename,
            content=content,
        )

    return {
        "success": True,
        "issue_id": issue_id,
        "issue_ref": issue.get("ref"),
        "taiga_url": f"http://localhost:9000/project/{project_slug}/issue/{issue.get('ref')}",
        "tags": tags,
        "attachment_id": attachment["id"] if attachment else None,
    }


@app.get("/project-info/{slug}")
def project_info(slug: str):
    """Helper to explore project structure"""
    client = TaigaClient()
    client.login()
    project = client.get_project_by_slug(slug)
    members = client.get_members(project["id"])
    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "members": [{"id": m["user"], "username": m["user_extra_info"]["username"]} for m in members],
    }



@app.post("/taiga-webhook")
async def taiga_webhook(request: Request):
    WEBHOOK_SECRET = "super-secret"
    # Optional: verify signature
    body = await request.body()
    sig = request.headers.get("X-TAIGA-WEBHOOK-SIGNATURE", "")
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha1).hexdigest()
    # if sig != expected: raise HTTPException(403)  # uncomment in prod

    payload = await request.json()
    print("✉️ Received webhook:", payload)
    
    event_type = payload.get("type")   # "issue"
    action = payload.get("action")     # "change"
    data = payload.get("data", {})

    # Detect closed
    change = payload.get("change", {})
    status_changed = change.get("diff", {}).get("status")
    
    if status_changed:
        new_status = status_changed.get("to", "")
        if "closed" in new_status.lower():
            issue_id = data.get("id")
            issue_ref = data.get("ref")
            subject = data.get("subject")
            print(f"✅ Issue #{issue_ref} '{subject}' was CLOSED (id={issue_id})")
            # → trigger your logic here (notify user, update your DB, etc.)

    return {"received": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5001, reload=True)
