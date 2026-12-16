"""Synthetic technical checks; no person or learning gain assessed."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from athena_sampling.mathcore import residual
from athena_sampling.lesson import prompt

ROOT=Path(__file__).resolve().parents[1]


class LessonTest(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(prefix="Athena sampling ")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.ws=self.root/"progress local"

    def call(self,*args,rc=0):
        p=subprocess.run([sys.executable,"-B","-S","-m","athena_sampling",*map(str,args)],
                         cwd=ROOT,capture_output=True)
        self.assertEqual(p.returncode,rc,(args,p.stdout,p.stderr))
        if rc==0:
            return json.loads(p.stdout)
        self.assertEqual(p.stdout,b"")

    def test_exact_math_and_cli(self):
        for f in range(31):
            for rate in range(1,18):
                h,fs=Fraction(f),Fraction(rate)
                v=residual(h,fs)
                self.assertEqual(abs(v),min(abs(h-k*fs) for k in range(33)))
                self.assertTrue(-fs/2 <= v < fs/2)
        for f,fs,want in (("7","10","3"),("3","10","3"),("17","8","1"),
                           ("0","4","0"),("30","6","0"),("5","10","5"),("15/2","10","5/2"),
                           ("23","12","1"),("32","15","2")):
            result=self.call("truth",f,fs,"--count",40)
            self.assertEqual(result["apparent_hz"],want)
            self.assertFalse(result["unique_source_inferred"])
            for point in result["points"]:
                self.assertEqual(Fraction(point["time_s"]),Fraction(point["n"])/Fraction(fs))
                self.assertEqual(point["value"],point["alias_value"])
        fine=self.call("truth","1/12345678901234567890123","1/98765432109876543210000","--count",64)
        for point in fine["points"]:
            self.assertEqual(point["value"],point["alias_value"])
        self.call("truth","1e-5","10",rc=2)
        self.call("truth","4","0",rc=2)
        self.call("truth","2","8","--count",257,rc=2)

    def test_prediction_probe_transfer_and_cold_replay(self):
        self.assertEqual(self.call("init",self.ws)["stage"],"warmup")
        self.assertNotIn("truth",self.call("prompt",self.ws))
        self.assertTrue(self.call("answer",self.ws,"3")["correct"])
        ambiguous=self.call("answer",self.ws,"7")
        self.assertFalse(ambiguous["correct"])
        self.assertEqual(ambiguous["stage"],"comparison")
        self.assertNotIn("truth",self.call("prompt",self.ws))
        self.call("answer",self.ws,"1",rc=2)
        first=self.call("answer",self.ws,"9","--source","17")
        self.assertEqual(first["probe_compatibility"],"COMPATIBLE_WITH_SUBTRACT_ONCE")
        self.assertTrue(self.call("answer",self.ws,"5","--reason","fold-to-band")["correct"])
        self.assertNotIn("truth",self.call("prompt",self.ws))
        transfer=self.call("answer",self.ws,"1","--reason","remainder-is-source")
        self.assertTrue(transfer["apparent_correct"])
        self.assertFalse(transfer["correct"])
        wait=self.call("prompt",self.ws)
        self.assertEqual(wait["status"],"WAITING_LOCAL_CLOCK")
        self.assertNotIn("source_hz",wait)
        self.call("answer",self.ws,"2","--reason","fold-to-band",rc=2)
        rehearsal=self.call("rehearse-delay","5","--reason","fold-to-band")
        self.assertEqual((rehearsal["status"],rehearsal["evidence"]),("REHEARSAL_ONLY","NOT_TIMED_EVIDENCE"))
        self.assertEqual(self.call("verify",self.ws)["attempts"],5)
        archive=self.root/"private snapshot"
        self.call("freeze",self.ws,archive)
        copy=self.root/"fresh local progress"
        self.assertEqual(self.call("restore",archive,copy)["attempts"],5)
        self.assertEqual(self.call("status",copy)["attempts"],self.call("status",self.ws)["attempts"])
        self.call("restore",archive,copy,rc=2)
        (archive/"SHA256").write_text("0"*64+"\n")
        self.call("restore",archive,self.root/"altered snapshot",rc=2)

    def test_probe_other_paths_and_pure_clock_examples(self):
        for i,source,alias,wanted in ((1,"1","1","COMPATIBLE_WITH_REMAINDER_AS_SOURCE"),
                                      (2,"17","1","AGREES_AT_PROBE"),
                                      (3,"17","4","INCONCLUSIVE")):
            ws=self.root/f"probe-{i}"
            self.call("init",ws)
            self.call("answer",ws,"3")
            self.call("answer",ws,"7")
            probe=self.call("answer",ws,alias,"--source",source)
            self.assertEqual(probe["probe_compatibility"],wanted)
        # Pure clock boundary fixture, never inserted as a learner attempt.
        simulated=[{"at":"2026-01-01T00:00:00+00:00"} for _ in range(5)]
        self.assertEqual(prompt(simulated,"2026-01-01T23:59:59+00:00")["status"],"WAITING_LOCAL_CLOCK")
        self.assertEqual(prompt(simulated,"2026-01-02T00:00:00+00:00")["stage"],"delayed")


if __name__=="__main__":
    unittest.main()
