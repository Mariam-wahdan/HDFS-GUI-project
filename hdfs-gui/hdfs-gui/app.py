#!/usr/bin/env python3
import os
import subprocess
import tempfile
import shutil
from flask import Flask, request, jsonify, send_from_directory, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)

ENV = os.environ.copy()
HADOOP_HOME = ENV.get("HADOOP_HOME", "/usr/local/hadoop")
ENV["PATH"] = ":".join([ENV.get("PATH", ""),
                        HADOOP_HOME + "/bin", HADOOP_HOME + "/sbin"])

P_PATH = {"name": "path", "label": "HDFS path", "placeholder": "/user/data", "default": "/"}
P_SRC = {"name": "src", "label": "Source", "placeholder": "/user/a.txt"}
P_DST = {"name": "dst", "label": "Destination", "placeholder": "/user/b.txt"}

COMMANDS = {
    "start-dfs":  {"group": "Services", "label": "Start HDFS",  "cmd": ["start-dfs.sh"],  "params": [], "timeout": 180},
    "stop-dfs":   {"group": "Services", "label": "Stop HDFS",   "cmd": ["stop-dfs.sh"],   "params": [], "timeout": 180},
    "start-yarn": {"group": "Services", "label": "Start YARN",  "cmd": ["start-yarn.sh"], "params": [], "timeout": 180},
    "stop-yarn":  {"group": "Services", "label": "Stop YARN",   "cmd": ["stop-yarn.sh"],  "params": [], "timeout": 180},
    "jps":        {"group": "Services", "label": "jps (running daemons)", "cmd": ["jps"], "params": []},
    "report":         {"group": "Admin", "label": "dfsadmin -report", "cmd": ["hdfs", "dfsadmin", "-report"], "params": []},
    "safemode-get":   {"group": "Admin", "label": "Safemode: status", "cmd": ["hdfs", "dfsadmin", "-safemode", "get"], "params": []},
    "safemode-leave": {"group": "Admin", "label": "Safemode: leave",  "cmd": ["hdfs", "dfsadmin", "-safemode", "leave"], "params": []},
    "df":             {"group": "Admin", "label": "df -h", "cmd": ["hdfs", "dfs", "-df", "-h"], "params": []},
    "fsck":           {"group": "Admin", "label": "fsck", "cmd": ["hdfs", "fsck", "{path}"], "params": [P_PATH]},
    "ls":     {"group": "Files", "label": "ls",    "cmd": ["hdfs", "dfs", "-ls", "{path}"], "params": [P_PATH]},
    "lsr":    {"group": "Files", "label": "ls -R", "cmd": ["hdfs", "dfs", "-ls", "-R", "{path}"], "params": [P_PATH]},
    "mkdir":  {"group": "Files", "label": "mkdir -p", "cmd": ["hdfs", "dfs", "-mkdir", "-p", "{path}"], "params": [P_PATH]},
    "touchz": {"group": "Files", "label": "touchz (empty file)", "cmd": ["hdfs", "dfs", "-touchz", "{path}"], "params": [P_PATH]},
    "cat":    {"group": "Files", "label": "cat",   "cmd": ["hdfs", "dfs", "-cat", "{path}"], "params": [P_PATH]},
    "tail":   {"group": "Files", "label": "tail",  "cmd": ["hdfs", "dfs", "-tail", "{path}"], "params": [P_PATH]},
    "du":     {"group": "Files", "label": "du -h", "cmd": ["hdfs", "dfs", "-du", "-h", "{path}"], "params": [P_PATH]},
    "cp":     {"group": "Files", "label": "cp",    "cmd": ["hdfs", "dfs", "-cp", "{src}", "{dst}"], "params": [P_SRC, P_DST]},
    "mv":     {"group": "Files", "label": "mv",    "cmd": ["hdfs", "dfs", "-mv", "{src}", "{dst}"], "params": [P_SRC, P_DST]},
    "rm":     {"group": "Files", "label": "rm",    "cmd": ["hdfs", "dfs", "-rm", "{path}"], "params": [P_PATH], "danger": True},
    "rmr":    {"group": "Files", "label": "rm -r", "cmd": ["hdfs", "dfs", "-rm", "-r", "{path}"], "params": [P_PATH], "danger": True},
    "put":    {"group": "Files", "label": "put (local -> HDFS)",
               "cmd": ["hdfs", "dfs", "-put", "-f", "{src}", "{dst}"],
               "params": [{"name": "src", "label": "Local path", "placeholder": "/home/bigdata/file.txt"}, P_DST]},
    "get":    {"group": "Files", "label": "get (HDFS -> local)",
               "cmd": ["hdfs", "dfs", "-get", "{src}", "{dst}"],
               "params": [{"name": "src", "label": "HDFS path", "placeholder": "/user/a.txt"},
                          {"name": "dst", "label": "Local path", "placeholder": "/home/bigdata/"}]},
    "chmod":  {"group": "Permissions", "label": "chmod",
               "cmd": ["hdfs", "dfs", "-chmod", "{mode}", "{path}"],
               "params": [{"name": "mode", "label": "Mode", "placeholder": "755"}, P_PATH]},
    "chown":  {"group": "Permissions", "label": "chown",
               "cmd": ["hdfs", "dfs", "-chown", "{owner}", "{path}"],
               "params": [{"name": "owner", "label": "Owner[:group]", "placeholder": "bigdata:bigdata"}, P_PATH]},
    "setrep": {"group": "Permissions", "label": "setrep",
               "cmd": ["hdfs", "dfs", "-setrep", "-w", "{n}", "{path}"],
               "params": [{"name": "n", "label": "Replication", "placeholder": "1"}, P_PATH]},
}


from extra_commands import EXTRA
COMMANDS.update(EXTRA)


def run(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, env=ENV, timeout=timeout)
        return p.returncode == 0, p.stdout
    except FileNotFoundError:
        return False, "Command not found: %s (check HADOOP_HOME in app.py)" % cmd[0]
    except subprocess.TimeoutExpired:
        return False, "Timeout after %ss" % timeout


def bad_value(v):
    return v.startswith("-") or "\n" in v or "\x00" in v


@app.route("/")
def index():
    for d in (os.path.join(BASE_DIR, "static"), BASE_DIR):
        if os.path.isfile(os.path.join(d, "index.html")):
            return send_from_directory(d, "index.html")
    return "index.html not found in %s/static/ or next to app.py" % BASE_DIR, 404


@app.route("/api/commands")
def commands():
    return jsonify({k: {kk: vv for kk, vv in v.items() if kk != "cmd"}
                    for k, v in COMMANDS.items()})


@app.route("/api/run", methods=["POST"])
def run_command():
    data = request.get_json(force=True)
    spec = COMMANDS.get(data.get("command"))
    if not spec:
        return jsonify(ok=False, output="Unknown command"), 400
    params = data.get("params", {})
    for p in spec["params"]:
        v = str(params.get(p["name"], "")).strip() or p.get("default", "")
        if not v or bad_value(v):
            return jsonify(ok=False, output="Invalid or missing parameter: " + p["name"]), 400
        params[p["name"]] = v
    cmd = [part.format(**params) for part in spec["cmd"]]
    ok, out = run(cmd, spec.get("timeout", 60))
    return jsonify(ok=ok, output=out, cmd=" ".join(cmd))


@app.route("/api/status")
def status():
    ok, out = run(["jps"])
    names = [l.split()[1] for l in out.splitlines() if len(l.split()) > 1] if ok else []
    wanted = ["NameNode", "DataNode", "SecondaryNameNode", "ResourceManager", "NodeManager"]
    return jsonify(daemons={d: (d in names) for d in wanted})


@app.route("/api/ls")
def ls():
    path = request.args.get("path", "/")
    if bad_value(path):
        return jsonify(ok=False, items=[], error="Invalid path"), 400
    ok, out = run(["hdfs", "dfs", "-ls", path])
    if not ok:
        return jsonify(ok=False, items=[], error=out)
    items = []
    for line in out.splitlines():
        parts = line.split(None, 7)
        if len(parts) < 8 or line.startswith("Found"):
            continue
        items.append({"perm": parts[0], "owner": parts[2], "group": parts[3],
                      "size": parts[4], "date": parts[5] + " " + parts[6],
                      "name": parts[7], "is_dir": parts[0].startswith("d")})
    return jsonify(ok=True, items=items)


@app.route("/api/upload", methods=["POST"])
def upload():
    f = request.files.get("file")
    dest = request.form.get("dest", "/").strip()
    if not f or bad_value(dest):
        return jsonify(ok=False, output="Missing file or invalid destination"), 400
    tmp = tempfile.mkdtemp()
    try:
        local = os.path.join(tmp, os.path.basename(f.filename))
        f.save(local)
        ok, out = run(["hdfs", "dfs", "-put", "-f", local, dest], 300)
        return jsonify(ok=ok, output=out or "Uploaded " + f.filename)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@app.route("/api/download")
def download():
    path = request.args.get("path", "")
    if not path or bad_value(path):
        return "Invalid path", 400
    tmp = tempfile.mkdtemp()
    local = os.path.join(tmp, os.path.basename(path.rstrip("/")))
    ok, out = run(["hdfs", "dfs", "-get", path, local], 300)
    if not ok or not os.path.isfile(local):
        shutil.rmtree(tmp, ignore_errors=True)
        return out or "Download failed", 400
    resp = send_file(local, as_attachment=True)
    resp.call_on_close(lambda: shutil.rmtree(tmp, ignore_errors=True))
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
