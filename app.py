import os
from flask import Flask

app = Flask(__name__)
application = app


@app.get("/hello")
def hello():
    dc = os.environ.get("DC", "")
    envn = os.environ.get("ENVN", "")
    pod = os.environ.get("POD", "")
    host_num = os.environ.get("HOST_NUM", "")
    return f"Hello World!!! from {dc}-{envn}-{pod}-{host_num} ..."


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
