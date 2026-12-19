# hello-webapp

Small Python Flask webapp exposing `GET /hello`. It reads these environment variables at runtime:

- `DC` (example: `RH`)
- `ENVN` (example: `DEV`)
- `POD` (example: `T1`)
- `HOST_NUM` (example: `01`)

Response format:

`Hello World!!! from <DC>-<ENVN>-<POD>-<HOST_NUM> .`

## Local run (optional)

```powershell
cd C:\Users\psdix\hello-webapp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DC="RH"; $env:ENVN="DEV"; $env:POD="T1"; $env:HOST_NUM="01"; $env:PORT="8080"
python app.py
```

Test:

```powershell
curl http://localhost:8080/hello
```

## Deploy to Red Hat OpenShift Sandbox (Web Console)

1. Log in to your Red Hat OpenShift Sandbox: https://developers.redhat.com/developer-sandbox
2. Open the OpenShift web console (Topology view).
3. Click **+Add** -> **Import from Git**.
4. Put this project in a Git repo you can access (GitHub/GitLab). For the Git URL, use your repo URL.
   - If you don't have a repo yet: create one, then copy `app.py` and `requirements.txt` into it and push.
5. Builder Image: select **Python** (OpenShift S2I Python builder). Keep defaults.
6. Application name / Name: `hello-webapp` (or any name).
7. Under **Deployment** (or **Environment variables**), add these 4 variables:
   - `DC` = `RH`
   - `ENVN` = `DEV`
   - `POD` = `T1`
   - `HOST_NUM` = `01`
8. Ensure a **Route** is created (check "Create a route to the application" / "Secure Route" optional).
9. Click **Create** and wait for the build to complete and the pod to be Running.

> Note: The Python S2I builder will install from `requirements.txt` and run `gunicorn` with `app:application` by default when a Flask app module is present.

## Deploy to Red Hat OpenShift Sandbox (CLI: `oc`)

Prereqs: `oc` CLI installed and logged in to your sandbox project.

```powershell
# 1) Login (copy the login command from the OpenShift web console -> your user -> Copy login command)
oc login --token=<TOKEN> --server=<SERVER>

# 2) Confirm project
oc project

# 3) Create app from your Git repo (Python S2I)
oc new-app python:3.11~<YOUR_GIT_REPO_URL> --name=hello-webapp

# 4) Set required environment variables
oc set env deployment/hello-webapp DC=RH ENVN=DEV POD=T1 HOST_NUM=01

# 5) Expose a public route
oc expose service/hello-webapp

# 6) Watch rollout
oc rollout status deployment/hello-webapp
oc get pods
oc get route hello-webapp
```

## Test the API

Get the route URL:

```powershell
$URL = oc get route hello-webapp -o jsonpath="{.spec.host}"
curl "http://$URL/hello"
```

Or in a browser open:

`http://<route-host>/hello`

Expected response:

`Hello World!!! from RH-DEV-T1-01 .`

## Update env vars later

```powershell
oc set env deployment/hello-webapp DC=RH ENVN=QA POD=T2 HOST_NUM=02
oc rollout status deployment/hello-webapp
curl "http://$(oc get route hello-webapp -o jsonpath='{.spec.host}')/hello"
```
