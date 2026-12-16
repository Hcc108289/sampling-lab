"""Freeze a standalone, fictional zero-phase cosine lesson from the real math CLI."""
from argparse import ArgumentParser
from base64 import b64encode
from fractions import Fraction
from hashlib import sha256
from html import escape
from pathlib import Path
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def put(p, data):
    with p.open("xb") as out:
        out.write(data)


def hx(b):
    return sha256(b).hexdigest()


def truth(f, fs, count):
    env=dict(os.environ,PYTHONUTF8="1",PYTHONNOUSERSITE="1")
    env.pop("PYTHONPATH",None)
    p=subprocess.run([sys.executable,"-B","-m","athena_sampling","truth",str(f),str(fs),"--count",str(count)],
                     cwd=ROOT,capture_output=True,stdin=subprocess.DEVNULL,timeout=20,env=env)
    need(p.returncode==0 and not p.stderr,"math CLI failed: "+p.stderr.decode())
    v=json.loads(p.stdout)
    need(Fraction(v["source_hz"])==f and Fraction(v["sample_rate_hz"])==fs
         and Fraction(v["nyquist_hz"])==Fraction(fs,2),"frequency rows did not match requested parameters")
    need(len(v["points"])==count and all(row["n"]==n and Fraction(row["time_s"])==Fraction(n,fs)
         for n,row in enumerate(v["points"])),"time grid did not match exact sample times")
    return v


def jscript(var,value,script):
    data=json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"))
    data=data.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return "const "+var+" = "+data+";\n"+(HERE/script).read_text(encoding="utf-8")


def shell(title,body,script,kind=""):
    hashed=b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
    style=(HERE/"style.css").read_text(encoding="utf-8")
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{hashed}'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>{escape(title)} | Sampling Lab</title><style>{style}</style></head>
<body><main class="{kind}">{body}</main><script>{script}</script></body></html>"""


def lesson(model):
    rows = "".join(f'<tr><th scope="row">{p["n"]}</th><td>{float(Fraction(p["time_s"])):.1f}</td>'
                   f'<td>{p["value"]:.3f}</td><td>{q["value"]:.3f}</td></tr>'
                   for p,q in zip(model["traces"]["10"]["7"]["points"],model["traces"]["10"]["3"]["points"]))
    table = f"""<table aria-label="每0.1秒两条候选余弦的采样值">
<thead><tr><th>点号</th><th>秒</th><th>7 Hz</th><th>3 Hz</th></tr></thead><tbody>{rows}</tbody></table>"""
    body = f"""<header><p class="eyebrow">SAMPLING LAB · 一节离线信号课</p>
<h1>只看这些点，能认出是哪条波吗？</h1>
<p class="lead">7 Hz 是信号一秒振动 7 次；10 Hz 是采样器一秒记 10 次，相邻两次相隔 0.10 秒。黑点才是实际记录，先别在点之间猜线。</p></header>
<div id="enhanced" hidden>
<figure><figcaption id="cadence">10 Hz：每 0.10 秒取一点。</figcaption>
<div class="button-row" id="compare-controls" hidden aria-label="只改变采样率">
<button type="button" id="rate10" aria-pressed="true">每秒取 10 点</button>
<button type="button" id="rate20" aria-pressed="false">每秒取 20 点</button></div>
<div class="plotbox" id="plot-wrap"><svg id="plot" class="plot" aria-hidden="true"></svg></div>
<div class="legend" id="legend" hidden><span><i class="key" aria-hidden="true"></i>7 Hz，实线／圆点</span>
<span><i class="key dash" aria-hidden="true"></i>3 Hz，虚线／方点</span><span>同值只画一颗黑点</span></div>
</figure>
<div class="live"><label class="slider-label" for="point">沿时间格读一点（可用方向键）</label>
<div class="slider-row"><input id="point" type="range" min="0" max="5" step="1" value="0" aria-describedby="sample-value">
<span id="sample-position">第 0 号 · 0.00 s</span></div>
<p id="sample-value" role="status" aria-live="polite"></p></div>
<section class="divider" id="predict"><span class="section-label">01 / 先猜一次</span>
<h2>只凭这些点，能确定原波一定是 7 Hz 吗？</h2>
<div class="button-row"><button data-guess="unique" aria-pressed="false" type="button">能确定</button>
<button data-guess="not-unique" aria-pressed="false" type="button">不能确定</button></div>
<p id="guess-readout" class="small" role="status"></p>
<button id="reveal" class="primary" type="button" disabled>叠上两条候选曲线</button></section>
<section class="divider" id="compare" hidden><span class="section-label">02 / 只换采样率</span>
<h2 id="compare-title" tabindex="-1">两条线不同，记录的点却可以相同</h2>
<p id="interpretation" class="explanation" role="status"></p>
<p class="small">切换上方图旁的采样率，图会移到第 1 个采样点。图上的实线与虚线不是采样器的连线。</p>
<details><summary>为什么 7 Hz 和 3 Hz 会踩中同一点？</summary>
<p>在第 n 个采样时刻 t=n/10，7 Hz 余弦的相位可写成整数圈再减去 3 Hz 的相位。余弦每转一圈重复，正负角的余弦相同，因此两个值一样。这里限定<strong>同相的单位余弦</strong>；不要照搬到任意相位的正弦。改成 20 Hz 能把这两条候选分开，不代表任意原波都能唯一恢复。</p>
{table}</details></section>
<section class="divider" id="probe" hidden><span class="section-label">03 / 同一个错答，可能有两种原因</span>
<h2>两个同学都把 17 Hz 用 10 Hz 采样答成了 7 Hz</h2>
<p>不改发送端，只把采样率换成 8 Hz。此时你会如何填写「原信号频率、表观频率」？</p>
<form id="probe-form">
<fieldset><legend>选一组，不确定也可以</legend>
<label class="probe-choice"><input type="radio" name="pair" value="subtract">原信号 17 Hz，表观 9 Hz</label>
<label class="probe-choice"><input type="radio" name="pair" value="rewrite">原信号 1 Hz，表观 1 Hz</label>
<label class="probe-choice"><input type="radio" name="pair" value="correct">原信号 17 Hz，表观 1 Hz</label>
<label class="probe-choice"><input type="radio" name="pair" value="unsure">暂时不确定</label></fieldset>
<button type="submit">核对这一次变化</button></form>
<p id="probe-feedback" class="explanation" role="status" aria-live="polite"></p>
<p class="small">一次选择只提示一种可能的解释，不是对学习者下诊断。</p></section>
</div>
<noscript><section class="divider"><h2>不用脚本，照着时间格读</h2>
<p>每 0.10 秒取一个点。只看表里的记录，不能判定连续波形唯一。两列一样，指的是这些时刻，不是两条波处处一样。</p>
{table}<p>每 0.05 秒取一点时，0.05 s 的 7 Hz 读数约为 −0.588，3 Hz 读数约为 +0.588。两条候选就能分开。</p></section></noscript>
<section class="divider" id="assessment-links">
<span class="section-label">练习 / 换一题，不带提示</span><h2>把同一个概念用到没见过的数字</h2>
<p><a href="transfer.html">去做独立迁移题</a>。答之前不显示检查结果。</p>
<p class="small"><a href="rehearse-delay.html">另做一次复习演练</a>。可自己隔一天再打开；本页不计时、不提醒，也不把它当成有记录的延时成绩。</p></section>
<footer>仅处理等间隔、无噪声、同相余弦。按钮和作答留在当前页面，不上传，也没有真人掌握率或留存证据。</footer>"""
    return shell("只看这些点",body,jscript("model",model,"lesson.js"))


def exercise(item,delayed):
    heading="隔一阵再练（不计正式成绩）" if delayed else "独立迁移：不再给图和提示"
    note=("这是不同的一题，打开时没有计时或验时间。不作为正式的 24 小时复测。"
          if delayed else "先独立填完再核对。请把原信号与采样点上看起来的频率分开。")
    f=escape(item["source"])
    fs=escape(item["fs"])
    body=f"""<header><p class="eyebrow">SAMPLING LAB · 独立练习</p><h1>{heading}</h1><p class="lead">{note}</p></header>
<section class="divider"><h2>{f} Hz 的同相单位余弦，以 {fs} Hz 均匀采样</h2>
<form id="independent-practice" hidden>
<div class="formgrid"><label class="answer">原信号频率（Hz）<input type="text" inputmode="decimal" name="source" autocomplete="off"></label>
<label class="answer">表观频率（Hz）<input type="text" inputmode="decimal" name="apparent" autocomplete="off"></label></div>
<label class="answer">你选择的理由<select name="why">
<option value="">请选择</option>
<option value="remainder-is-source">采样器把源信号改成了余数。</option>
<option value="subtract-once">从原频率减一次采样率，就一定得到结果。</option>
<option value="fold-to-band">源信号不变；表观频率要折到可观察频带内。</option>
<option value="unsure">我暂时说不出理由。</option></select></label>
<div class="button-row"><button class="primary" type="submit">填完后核对</button></div>
</form>
<p id="answer-status" class="explanation" role="status" aria-live="polite" hidden></p>
<noscript><p>关闭脚本时，请把两项频率与理由写在纸上，再展开核对。</p>
<details><summary>写完后展开</summary><p>{escape(item["explanation"])}</p></details></noscript></section>
<p><a href="index.html">回到采样实验</a></p>
<footer>你的输入只留在本页，不上传、不保存；这里不是考试监考或学习成效证明。</footer>"""
    return shell(heading,body,jscript("item",item,"exercise.js"),"practice")


# END_LESSON_AND_EXERCISE
def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("new_dir",type=Path)
    a=parser.parse_args()
    try:
        out=a.new_dir.resolve()
        out.mkdir()
        traces={str(fs):{str(f):truth(f,fs,fs//2+1) for f in (7,3)} for fs in (10,20)}
        demo=traces["10"]
        need(Fraction(demo["7"]["apparent_hz"])==3 and all(
            p["value"]==q["value"] for p,q in zip(demo["7"]["points"],demo["3"]["points"])),
            "7 and 3 Hz vectors no longer have the same samples at 10 Hz")
        pd=traces["20"]
        need(pd["7"]["points"][1]["value"]!=pd["3"]["points"][1]["value"],
             "replacement 20 Hz contrast no longer splits the chosen point")
        before=truth(17,10,2)
        probe=truth(17,8,2)
        need(Fraction(before["apparent_hz"])==3 and Fraction(probe["apparent_hz"])==1,"probe answer changed")
        model={"traces":traces,"probeFeedback":{
            "subtract":"这个回答与「只减一次」相符。17−8=9，9 Hz 还超出 8 Hz 采样的半采样带宽 4 Hz。继续折回，17−2×8=1；原信号仍为 17 Hz。",
            "rewrite":"这个回答可能混淆了源与记录。采样器不改发送端的 17 Hz；在新时间格上，点与 1 Hz 余弦相同，不能说原波变成了 1 Hz。",
            "correct":"两项分别为 17 Hz 与 1 Hz。只换采样时刻，源没变；17−2×8=1，在 0 至 4 Hz 内。",
            "unsure":"现在不能判断是哪种想法。先分别写原频率和表观频率，再思考 1 Hz 为什么不等于真的换了源。",
        }}
        def example(f,fs,label):
            r=truth(f,fs,2)
            value=r["apparent_hz"]
            k=(Fraction(r["source_hz"])-Fraction(r["signed_residual_hz"]))/fs
            need(k.denominator==1,"incompatible signed residual")
            formula=f"{f}−{k}×{fs}={r['signed_residual_hz']}"
            return {"label":label,"source":r["source_hz"],"fs":r["sample_rate_hz"],"apparent":value,
                    "reason":"fold-to-band","explanation":f"原信号仍是 {f} Hz。{formula}，落在正负半采样率之间；作为同相余弦的表观频率取绝对值，得到 {value} Hz。"}
        immediate=example(23,12,"INDEPENDENT_TRANSFER_PRACTICE")
        delayed=example(29,12,"NOT_TIMED_EVIDENCE")
        need(immediate["apparent"]=="1" and delayed["apparent"]=="5","practice numeric fixture changed")
        written={"index.html":lesson(model),"transfer.html":exercise(immediate,False),
                 "rehearse-delay.html":exercise(delayed,True)}
        for name,b in written.items():
            put(out/name,b.encode("utf-8"))
        proof={"synthetic":True,"learned_effect_unmeasured":True,"source_phase":"zero",
               "math_cli":"athena_sampling truth","trace_checks_sha256":hx(json.dumps(traces,sort_keys=True).encode()),
               "files":{name:hx(v.encode("utf-8")) for name,v in written.items()}}
        put(out/"proof.json",(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode())
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as error:
        parser.exit(2,f"Lesson generation refused: {error}\n")
    print("Open index.html in the new directory. The lesson needs no network.")


if __name__=="__main__":
    main()
