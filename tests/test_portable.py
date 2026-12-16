"""Build and use the math and learning sequence through the real installed app."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Portable(unittest.TestCase):
    def test_installed_math_and_lifecycle(self):
        with TemporaryDirectory(prefix="fictional learning 中文 ") as td:
            p=Path(td)
            def run(*args,rc=0):
                a=subprocess.run([sys.executable,"-B",*map(str,args)],cwd=p,capture_output=True,timeout=35)
                self.assertEqual(a.returncode,rc,a.stderr.decode(errors="replace"))
                return a.stdout
            setup=ROOT/"tools/portable.py"
            b=p/"reviewed.pyz"; c=p/"second.pyz"; local=p/"dedicated app"
            dg=run(setup,"build",ROOT,b).decode().strip()
            self.assertEqual(dg,run(setup,"build",ROOT,c).decode().strip())
            self.assertEqual(b.read_bytes(),c.read_bytes())
            run(setup,"install",b,"0"*64,local,rc=2)
            self.assertFalse(local.exists())
            run(setup,"install",b,dg,local)
            run(setup,"install",b,dg,local,rc=2)
            app=local/"Athena.pyz"
            def call(*args,rc=0):
                o=run(app,*args,rc=rc)
                return json.loads(o) if rc==0 and o.strip() else None
            observations=call("truth","17","8","--count",17)
            self.assertEqual(observations["source_hz"],"17")
            self.assertEqual(observations["apparent_hz"],"1")
            self.assertTrue(all(x["value"]==x["alias_value"] for x in observations["points"]))
            ws=p/"new progress"; frozen=p/"frozen"; copy=p/"restored"
            first=call("init",ws)
            self.assertEqual(first["stage"],"warmup")
            self.assertNotIn("truth",first)
            call("answer",ws,3)
            call("answer",ws,7)
            r=call("answer",ws,9,"--source",17)
            self.assertEqual(r["probe_compatibility"],"COMPATIBLE_WITH_SUBTRACT_ONCE")
            call("answer",ws,5)
            before=call("prompt",ws)
            self.assertEqual(before["stage"],"transfer")
            self.assertNotIn("truth",before)
            self.assertTrue(call("answer",ws,1,"--reason","fold-to-band")["correct"])
            self.assertEqual(call("prompt",ws)["status"],"WAITING_LOCAL_CLOCK")
            call("answer",ws,2,rc=2)
            self.assertEqual(call("rehearse-delay",5)["evidence"],"NOT_TIMED_EVIDENCE")
            call("freeze",ws,frozen)
            call("restore",frozen,copy)
            self.assertEqual(call("status",copy),call("status",ws))
            call("verify",copy)
            note=local/"keep.txt"
            note.write_bytes(b"keep")
            run(setup,"uninstall",local,dg,rc=2)
            self.assertEqual(note.read_bytes(),b"keep")
            note.unlink()
            run(setup,"uninstall",local,dg)
            self.assertFalse(local.exists())
            self.assertTrue(ws.is_dir() and frozen.is_dir() and copy.is_dir())
