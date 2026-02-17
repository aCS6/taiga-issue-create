import httpx

TAIGA_URL = "http://localhost:9000"
TAIGA_USERNAME = "admin"
TAIGA_PASSWORD = "admin123"


class TaigaClient:
    def __init__(self):
        self.base = TAIGA_URL
        self.token = None
        self.client = httpx.Client(base_url=self.base, timeout=15)

    def login(self):
        r = self.client.post("/api/v1/auth", json={
            "type": "normal",
            "username": TAIGA_USERNAME,
            "password": TAIGA_PASSWORD,
        })
        r.raise_for_status()
        self.token = r.json()["auth_token"]
        self.client.headers.update({"Authorization": f"Bearer {self.token}"})

    def get_project_by_slug(self, slug: str):
        r = self.client.get(f"/api/v1/projects/by_slug?slug={slug}")
        r.raise_for_status()
        return r.json()

    def get_userstory_statuses(self, project_id: int):
        r = self.client.get(f"/api/v1/userstory-statuses?project={project_id}")
        r.raise_for_status()
        return r.json()

    def create_issue(self, project_id: int, subject: str, description: str,
                     priority_name: str, tags: list[str], assigned_to: int = None):
        # Get priorities
        r = self.client.get(f"/api/v1/priorities?project={project_id}")
        priorities = {p["name"].lower(): p["id"] for p in r.json()}
        priority_id = priorities.get(priority_name.lower(), list(priorities.values())[0])

        # Get issue types
        r = self.client.get(f"/api/v1/issue-types?project={project_id}")
        issue_types = r.json()
        issue_type_id = issue_types[0]["id"]  # just grab first

        # Get severities
        r = self.client.get(f"/api/v1/severities?project={project_id}")
        severity_id = r.json()[0]["id"]

        # Get statuses
        r = self.client.get(f"/api/v1/issue-statuses?project={project_id}")
        status_id = r.json()[0]["id"]

        payload = {
            "project": project_id,
            "subject": subject,
            "description": description,
            "priority": priority_id,
            "type": issue_type_id,
            "severity": severity_id,
            "status": status_id,
            "tags": tags,
        }
        if assigned_to:
            payload["assigned_to"] = assigned_to

        r = self.client.post("/api/v1/issues", json=payload)
        r.raise_for_status()
        return r.json()

    def attach_file_to_issue(self, issue_id: int, project_id: int, filename: str, content: bytes):
        files = {"attached_file": (filename, content)}
        data = {"object_id": issue_id, "project": project_id}
        r = self.client.post("/api/v1/issues/attachments", data=data, files=files)
        r.raise_for_status()
        return r.json()

    def get_members(self, project_id: int):
        r = self.client.get(f"/api/v1/memberships?project={project_id}")
        r.raise_for_status()
        return r.json()