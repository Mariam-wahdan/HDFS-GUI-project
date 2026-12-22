P_PATH = {"name": "path", "label": "HDFS path", "placeholder": "/user/data", "default": "/"}


def L(n, label, ph):
    return {"name": n, "label": label, "placeholder": ph}


SRC_L = L("src", "Local path", "/home/bigdata/file.txt")
DST_H = L("dst", "HDFS destination", "/user/data")
SRC_H = L("src", "HDFS path", "/user/data/file.txt")
DST_L = L("dst", "Local destination", "/home/bigdata/")


def C(group, label, cmd, params, **kw):
    d = {"group": group, "label": label, "cmd": cmd, "params": params}
    d.update(kw)
    return d


EXTRA = {
    "copyFromLocal": C("Transfer", "copyFromLocal", ["hdfs", "dfs", "-copyFromLocal", "-f", "{src}", "{dst}"], [SRC_L, DST_H]),
    "moveFromLocal": C("Transfer", "moveFromLocal", ["hdfs", "dfs", "-moveFromLocal", "{src}", "{dst}"], [SRC_L, DST_H]),
    "copyToLocal":   C("Transfer", "copyToLocal", ["hdfs", "dfs", "-copyToLocal", "{src}", "{dst}"], [SRC_H, DST_L]),
    "getmerge":      C("Transfer", "getmerge", ["hdfs", "dfs", "-getmerge", "{src}", "{dst}"],
                       [L("src", "HDFS dir", "/output-MR"), L("dst", "Local output file", "/home/bigdata/merged.txt")]),
    "appendToFile":  C("Transfer", "appendToFile", ["hdfs", "dfs", "-appendToFile", "{src}", "{dst}"],
                       [SRC_L, L("dst", "HDFS file", "/user/data/file.txt")]),
    "ls-h":     C("Inspect", "ls -h", ["hdfs", "dfs", "-ls", "-h", "{path}"], [P_PATH]),
    "du-s":     C("Inspect", "du -s -h (total)", ["hdfs", "dfs", "-du", "-s", "-h", "{path}"], [P_PATH]),
    "count":    C("Inspect", "count -q -h", ["hdfs", "dfs", "-count", "-q", "-h", "{path}"], [P_PATH]),
    "stat":     C("Inspect", "stat", ["hdfs", "dfs", "-stat", "%n %F %b %r %u %y", "{path}"], [P_PATH]),
    "text":     C("Inspect", "text", ["hdfs", "dfs", "-text", "{path}"], [P_PATH]),
    "checksum": C("Inspect", "checksum", ["hdfs", "dfs", "-checksum", "{path}"], [P_PATH]),
    "find":     C("Inspect", "find -name", ["hdfs", "dfs", "-find", "{path}", "-name", "{pattern}"],
                  [P_PATH, L("pattern", "Name pattern", "*.txt")]),
    "test":     C("Inspect", "test -e (exists?)", ["hdfs", "dfs", "-test", "-e", "{path}"], [P_PATH]),
    "getfacl":  C("Inspect", "getfacl", ["hdfs", "dfs", "-getfacl", "{path}"], [P_PATH]),
    "fsck-blocks": C("Inspect", "fsck blocks/locations", ["hdfs", "fsck", "{path}", "-files", "-blocks", "-locations"], [P_PATH]),
    "chgrp":    C("Permissions", "chgrp", ["hdfs", "dfs", "-chgrp", "{group}", "{path}"],
                  [L("group", "Group", "supergroup"), P_PATH]),
    "rm-skip":  C("Files", "rm -r -skipTrash", ["hdfs", "dfs", "-rm", "-r", "-skipTrash", "{path}"], [P_PATH], danger=True),
    "expunge":  C("Files", "expunge (empty trash)", ["hdfs", "dfs", "-expunge"], [], danger=True),
    "setquota":      C("Admin", "setQuota (files count)", ["hdfs", "dfsadmin", "-setQuota", "{n}", "{path}"],
                       [L("n", "Max names", "1000"), P_PATH]),
    "setspacequota": C("Admin", "setSpaceQuota", ["hdfs", "dfsadmin", "-setSpaceQuota", "{n}", "{path}"],
                       [L("n", "Space (e.g. 10g)", "10g"), P_PATH]),
    "clrquota":      C("Admin", "clrQuota", ["hdfs", "dfsadmin", "-clrQuota", "{path}"], [P_PATH]),
    "refreshNodes":  C("Admin", "refreshNodes", ["hdfs", "dfsadmin", "-refreshNodes"], []),
    "printTopology": C("Admin", "printTopology", ["hdfs", "dfsadmin", "-printTopology"], []),
    "getconf":       C("Admin", "getconf -confKey", ["hdfs", "getconf", "-confKey", "{key}"],
                       [L("key", "Config key", "dfs.replication")]),
    "version":       C("Admin", "hdfs version", ["hdfs", "version"], []),
    "help":          C("Admin", "dfs -help", ["hdfs", "dfs", "-help"], []),
}
