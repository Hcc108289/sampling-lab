"""Private local course attempts and deterministic snapshot replay."""
from contextlib import contextmanager
from hashlib import sha256
import json
import sqlite3
import stat
from . import lesson

CAP=1024*1024
SNAP="athena.progress-snapshot.v1"
ZERO="0"*64


def need(q,m):
    if not q:
        raise ValueError(m)


def h(b):
    return sha256(b).hexdigest()


def enc(o):
    return (json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def dec(b):
    def pairs(items):
        out=dict(items)
        need(len(items)==len(out),"duplicate JSON key")
        return out
    def bad(_):
        raise ValueError("nonfinite number")
    return json.loads(b.decode("utf-8"),object_pairs_hook=pairs,parse_constant=bad)


def raw(path,limit=CAP):
    meta=path.lstat()
    need(stat.S_ISREG(meta.st_mode) and not getattr(meta,"st_file_attributes",0)&0x400
         and meta.st_size<=limit,"invalid file type or size")
    with path.open("rb") as f:
        b=f.read(limit+1)
    need(len(b)==meta.st_size,"file changed while reading")
    return b


def put(path,b):
    with path.open("xb") as f:
        f.write(b)


def setup(db):
    db.execute("CREATE TABLE attempts (id INTEGER PRIMARY KEY, response BLOB, result BLOB, checksum TEXT)")


@contextmanager
def opened(root,new=False):
    file=root/"progress.sqlite"
    if new:
        root.mkdir(mode=0o700)
        db=sqlite3.connect(file,timeout=5)
    else:
        meta=file.lstat()
        need(stat.S_ISREG(meta.st_mode) and not getattr(meta,"st_file_attributes",0)&0x400,
             "invalid progress store")
        db=sqlite3.connect(file.resolve().as_uri()+"?mode=rw",uri=True,timeout=5)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            if new:
                setup(db)
            yield db
    finally:
        db.close()


def results(db):
    return [dec(r[0]) for r in db.execute("SELECT result FROM attempts ORDER BY id")]


def record(db,data):
    need(isinstance(data,dict) and set(data)=={"guess","source","reason","at"},"invalid answer record")
    old=results(db)
    outcome=lesson.grade(old,data["guess"],data["source"],data["reason"],data["at"])
    prev=db.execute("SELECT checksum FROM attempts ORDER BY id DESC LIMIT 1").fetchone()
    b,c=enc(data),enc(outcome)
    n=len(old)+1
    checksum=h(enc([n,prev[0] if prev else ZERO,h(b),h(c)]))
    db.execute("INSERT INTO attempts VALUES (?,?,?,?)",(n,b,c,checksum))
    return outcome


def snapshot(db):
    return {"schema":SNAP,"events":[{"n":n,"response":dec(b),"sha256":d}
                    for n,b,d in db.execute("SELECT id,response,checksum FROM attempts ORDER BY id")]}


def replay(db,obj):
    need(isinstance(obj,dict) and set(obj)=={"schema","events"} and obj["schema"]==SNAP
         and isinstance(obj["events"],list) and len(obj["events"])<=len(lesson.STAGES),"invalid snapshot")
    for n,r in enumerate(obj["events"],1):
        need(isinstance(r,dict) and set(r)=={"n","response","sha256"} and type(r["n"]) is int
             and r["n"]==n,"invalid answer sequence")
        record(db,r["response"])
        digest=db.execute("SELECT checksum FROM attempts WHERE id=?",(n,)).fetchone()[0]
        need(digest==r["sha256"],"answer replay digest mismatch")


def verify(db):
    fresh=sqlite3.connect(":memory:")
    try:
        setup(fresh)
        replay(fresh,snapshot(db))
        query="SELECT * FROM attempts ORDER BY id"
        need(fresh.execute(query).fetchall()==db.execute(query).fetchall(),"saved response/replay differences")
    finally:
        fresh.close()
    return {"status":"VERIFIED","attempts":len(results(db))}
