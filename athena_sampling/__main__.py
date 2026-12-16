"""Explore uniform cosine sampling without an account or service."""
from argparse import ArgumentParser
from pathlib import Path
import sqlite3
import sys
from . import __version__,lesson,storage as s
from .mathcore import truth


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="action",required=True)
    for name,args in (("truth",("f","fs")),("init",("destination",)),("prompt",("ws",)),
                      ("answer",("ws","apparent")),("status",("ws",)),("verify",("ws",)),
                      ("freeze",("ws","destination")),("restore",("snapshot","destination")),
                      ("rehearse-delay",("apparent",))):
        a=sub.add_parser(name)
        for arg in args:
            a.add_argument(arg,type=Path if arg in ("ws","destination","snapshot") else str)
        if name=="truth":
            a.add_argument("--count",type=int,default=16)
        if name in ("answer","rehearse-delay"):
            a.add_argument("--reason",choices=lesson.REASONS,default="unsure")
        if name=="answer":
            a.add_argument("--source")
    a=p.parse_args(argv)
    try:
        if a.action=="truth":
            out=truth(a.f,a.fs,a.count)
        elif a.action=="rehearse-delay":
            out=lesson.rehearse(a.apparent,a.reason)
        elif a.action=="init":
            with s.opened(a.destination,True) as db:
                out=lesson.prompt(s.results(db),lesson.now())
        elif a.action=="restore":
            b=s.raw(a.snapshot/"snapshot.json")
            s.need(s.raw(a.snapshot/"SHA256",65)==(s.h(b)+"\n").encode(),"snapshot seal mismatch")
            obj=s.dec(b)
            probe=sqlite3.connect(":memory:")
            try:
                s.setup(probe)
                s.replay(probe,obj)
            finally:
                probe.close()
            with s.opened(a.destination,True) as db:
                s.replay(db,obj)
                out=s.verify(db)
        else:
            with s.opened(a.ws) as db:
                if a.action=="verify":
                    out=s.verify(db)
                elif a.action=="prompt":
                    out=lesson.prompt(s.results(db),lesson.now())
                elif a.action=="answer":
                    out=s.record(db,{"guess":a.apparent,"source":a.source,"reason":a.reason,"at":lesson.now()})
                elif a.action=="status":
                    history=s.results(db)
                    out={"schema":"athena.progress.v1","attempts":history,
                         "next":lesson.prompt(history,lesson.now()),"result_limit":"not learning-gain evidence"}
                else:
                    s.verify(db)
                    b=s.enc(s.snapshot(db))
                    a.destination.mkdir(mode=0o700)
                    s.put(a.destination/"snapshot.json",b)
                    s.put(a.destination/"SHA256",(s.h(b)+"\n").encode("ascii"))
                    out={"status":"FROZEN_PRIVATE_PROGRESS","sha256":s.h(b)}
    except (ValueError,TypeError,KeyError,ZeroDivisionError,RecursionError,sqlite3.Error,OSError) as e:
        print("Local lesson operation refused or could not complete.",file=sys.stderr)
        return 2
    sys.stdout.buffer.write(s.enc(out))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
