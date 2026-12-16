"""Prediction, one separating probe, feedback and paced independent items."""
from datetime import datetime,timedelta,timezone
from .mathcore import hz,truth

REASONS=("fold-to-band","subtract-once","remainder-is-source","unsure")
STAGES=(
    ("warmup","7","10","Predict what a 7 Hz cosine may look like at 10 samples each second. A sample is just one measurement at n/fs."),
    ("comparison","17","10","Predict the apparent cosine frequency. Keep the given physical source separate from the appearance of sampled points."),
    ("probe","17","8","Only the sampling rate changes. Enter both the physical source rate and apparent frequency."),
    ("practice","19","12","Choose the apparent rate and explain what repeated sample phases imply."),
    ("transfer","23","12","New setting: a light varies sinusoidally. Enter the apparent rate and select a physical explanation."),
    ("delayed","32","15","New setting: a sensor sees a zero-phase cosine. Enter the apparent rate and select a physical explanation."),
)
REHEARSAL=("delay-rehearsal","29","12","Separate pacing rehearsal; not the formal delayed item.")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_clock(label):
    d=datetime.fromisoformat(label)
    if d.utcoffset()!=timedelta(0):
        raise ValueError("expected recorded UTC offset")
    return d


def options():
    return {
       "fold-to-band":"Different cosines can share the sample points; use the one in the baseband, without changing the source.",
       "subtract-once":"Only subtract one copy of the sample rate.",
       "remainder-is-source":"The digital remainder is the new physical source frequency.",
       "unsure":"Not yet sure.",
    }


def prompt(results,at):
    clock=parse_clock(at)
    i=len(results)
    if i>=len(STAGES):
        return {"status":"COMPLETE","attempts":i,"claim":"exercise completion, not proof of learning"}
    name,f,fs,instruction=STAGES[i]
    if name=="delayed":
        due=parse_clock(results[-1]["at"])+timedelta(hours=24)
        if clock<due:
            return {"status":"WAITING_LOCAL_CLOCK","stage":"delayed","not_before":due.isoformat(),
                    "evidence":"LOCAL_CLOCK_NOT_INDEPENDENTLY_TRUSTED"}
    out={"status":"PREDICT_FIRST","stage":name,"source_hz":f,"sample_rate_hz":fs,"instruction":instruction}
    if name=="probe":
        out["requires_source_answer"]=True
    if name in ("practice","transfer","delayed"):
        out["reason_choices"]=options()
    return out


def feedback(stage,guess,source,reason,results,at):
    name,f,fs,_=stage
    t=truth(f,fs,16)
    g=hz(guess)
    reason_ok=reason=="fold-to-band"
    apparent_ok=g==hz(t["apparent_hz"])
    pair=None
    if name=="probe":
        if source is None:
            raise ValueError("probe requires both source and apparent frequencies")
        pair=(hz(source),g)
    elif source is not None:
        raise ValueError("source answer only required for probe")
    if reason not in REASONS:
        raise ValueError("unsupported explanation")
    evidence="LOCAL_CLOCK_NOT_INDEPENDENTLY_TRUSTED" if name=="delayed" else "LOCAL_EXERCISE_ONLY"
    correct=apparent_ok and (pair is None or pair[0]==hz(f))
    if name in ("transfer","delayed","delay-rehearsal"):
        correct=correct and reason_ok
    label=None
    hint=None
    if name=="probe":
        shared_error=results[-1]["stage"]=="comparison" and results[-1]["guess_hz"]=="7"
        if pair==(17,1):
            label="AGREES_AT_PROBE"
            hint="The source is still 17 Hz. With 8 Hz sampling its offset from two sample-rate multiples is 1 Hz."
        elif shared_error and pair==(17,9):
            label="COMPATIBLE_WITH_SUBTRACT_ONCE"
            hint="Subtracting once gives 9 Hz, outside the 0–4 Hz band. Compare with two copies of 8 Hz instead."
        elif shared_error and pair==(1,1):
            label="COMPATIBLE_WITH_REMAINDER_AS_SOURCE"
            hint="1 Hz identifies a cosine sharing the sample points. Changing the sampler did not alter the source."
        else:
            label="INCONCLUSIVE"
            hint="This response does not distinguish the declared examples. Compare measured points without labeling the learner."
    explanation=("For each sample time n/fs, changing the frequency by an integer multiple of fs "
                 "adds whole turns. Cosine also gives the same value at opposite phases. "
                 "Therefore the displayed baseband cosine can share every point without being the physical source.")
    out={"status":"RECORDED","stage":name,"at":at,"guess_hz":str(g),"source_answer_hz":str(pair[0]) if pair else None,
         "reason":reason,"correct":correct,"apparent_correct":apparent_ok,"reason_correct":reason_ok,
         "truth":t,"explanation":explanation,"evidence":evidence}
    if label:
        out.update(probe_compatibility=label, next_hint=hint)
    return out


def grade(results,guess,source,reason,at):
    if results and parse_clock(at)<parse_clock(results[-1]["at"]):
        raise ValueError("local clock moved backwards")
    available=prompt(results,at)
    if available["status"]!="PREDICT_FIRST":
        raise ValueError("no current unanswered item")
    return feedback(STAGES[len(results)],guess,source,reason,results,at)


def rehearse(guess,reason):
    r=feedback(REHEARSAL,guess,None,reason,[],now())
    return {**r,"status":"REHEARSAL_ONLY","evidence":"NOT_TIMED_EVIDENCE"}
