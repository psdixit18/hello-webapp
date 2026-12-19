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

1. Log in to the Red Hat OpenShift Sandbox and open the OpenShift web console (Developer perspective).
2. Click **+Add** -> **Import from Git**.
3. Enter your Git repo URL (repo must contain `app.py`, `requirements.txt`, `wsgi.py`).
4. Select the **Python** builder image (S2I).
5. Set a Name (example: `hello-webapp-git`).
6. Choose the resource type:
   - **Serverless Deployment (Knative Service)**: recommended on Sandbox. A public URL/Route is created automatically; pods scale to 0 when idle (first request may take a moment to wake).
   - **Deployment**: creates a regular Deployment/Service; you can expose a Route.
7. Under **Deployment** / **Environment variables** (or **Build/Deploy configuration**), add:
   - `DC` = `RH`
   - `ENVN` = `DEV`
   - `POD` = `T1`
   - `HOST_NUM` = `01`
8. Click **Create** and wait for the build to complete.

> Note: The Python S2I builder installs from `requirements.txt` and runs Gunicorn with `app:application` when a Flask app module is present.

### Update env vars later (Console)

- **Serverless (Knative Service):** Topology -> click the service -> side panel -> **Actions** -> **Edit Service** (or **Edit <name>**) -> expand the container -> add/update Environment variables -> Save. This creates a new revision.
- **Regular Deployment:** Topology -> click the deployment -> **Environment** tab (or Actions -> **Edit Deployment**) -> add/update variables -> Save (triggers a rollout).

### Redeploy later (Console)

1. Push your code change to the Git repo.
2. Go to **Builds** -> `hello-webapp-git` -> **Start build** (or Topology -> service -> **Actions** -> **Start Build**) and wait for it to complete.
3. **Serverless (Knative Service):** after the build, check that a new revision appears under **Revisions**. If it does not, force one:
   - Topology -> click `hello-webapp-git` -> **Actions** -> **Edit Service** -> **YAML**.
   - Set `spec.template.spec.containers[0].image` to the new image digest shown on the ImageStream tag / completed build (for example `image-registry.openshift-image-registry.svc:5000/<PROJECT>/hello-webapp-git@sha256:<DIGEST>`).
   - Under `spec.template.metadata.annotations`, add or change a key such as `force-redeploy-at` with the current timestamp. This guarantees a new revision even when the digest is unchanged.
   - **Save**. Verify with `oc get rev` or by curling the route URL.
4. **Regular Deployment:** Topology -> click the deployment -> **Actions** -> **Restart rollout**, or edit the deployment image to the new digest and save.

## Deploy / manage with CLI (`oc`)

Prereqs: `oc` CLI installed and logged in (`oc login ...`, then `oc project`).

Check which resource type you have:

```powershell
oc get ksvc
oc get deploy,svc,route
```

### A) Serverless (Knative Service / `ksvc`)

If deployed as a Knative Service (example name: `hello-webapp-git`), set env vars by patching the service (creates a new revision):

```powershell
@'
[{"op":"add","path":"/spec/template/spec/containers/0/env","value":[
  {"name":"DC","value":"RH"},
  {"name":"ENVN","value":"DEV"},
  {"name":"POD","value":"T1"},
  {"name":"HOST_NUM","value":"01"}
]}]
'@ | Set-Content env-patch.json

oc patch ksvc/hello-webapp-git --type=json --patch-file env-patch.json
oc get ksvc hello-webapp-git
oc get rev
```

Get the URL and test (first request wakes the app if scaled to zero):

```powershell
$URL = oc get ksvc hello-webapp-git -o jsonpath="{.status.url}"
curl "$URL/hello"
```

Notes:
- `oc set env ksvc/...` may fail on some `oc` clients with a Knative kind-registration error; the JSON patch above works.
- Do not set env vars on revision deployments (`hello-webapp-git-0000x-deployment`); Knative owns them and replaces them on new revisions.

#### Redeploy / force image edit (Knative)

A new build does not always create a new Knative revision. To force the service onto the latest image:

```powershell
# 1) Rebuild from the Git repo
oc start-build hello-webapp-git --follow

# 2) Get the digest of the image just pushed to the ImageStream tag
$digest = oc get istag hello-webapp-git:latest -o jsonpath='{.image.metadata.name}'

# 3) Patch the ksvc image to that digest and add a template annotation to force a new revision
$patch = @(
  @{ op='replace'; path='/spec/template/spec/containers/0/image'; value="image-registry.openshift-image-registry.svc:5000/psdixit18-dev/hello-webapp-git@$digest" },
  @{ op='add'; path='/spec/template/metadata/annotations/force-redeploy-at'; value=(Get-Date -Format o) }
)
ConvertTo-Json -InputObject $patch -Compress | Set-Content "$env:TEMP\ksvc-image.json"
oc patch ksvc/hello-webapp-git --type=json --patch-file "$env:TEMP\ksvc-image.json"

# 4) Verify the new revision and test
oc get rev
curl.exe -s "$(oc get ksvc hello-webapp-git -o jsonpath='{.status.url}')/hello"
```

If no new revision appears after `oc start-build`, re-run step 3 — the annotation changes `spec.template`, which always creates a new revision.

### B) Regular Deployment

```powershell
# Create from Git (Python S2I)
oc new-app python:3.11~<YOUR_GIT_REPO_URL> --name=hello-webapp

# Set env vars
oc set env deployment/hello-webapp DC=RH ENVN=DEV POD=T1 HOST_NUM=01

# Expose and test
oc expose service/hello-webapp
oc rollout status deployment/hello-webapp
$URL = oc get route hello-webapp -o jsonpath="{.spec.host}"
curl "http://$URL/hello"
```

Update env vars later:

```powershell
oc set env deployment/hello-webapp DC=RH ENVN=QA POD=T2 HOST_NUM=02
oc rollout status deployment/hello-webapp
```

Redeploy (Regular Deployment):

```powershell
oc start-build <BUILD_CONFIG> --follow
oc rollout restart deployment/hello-webapp
oc rollout status deployment/hello-webapp
```
