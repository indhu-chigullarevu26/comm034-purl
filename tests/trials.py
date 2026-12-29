"""Each scenario writes fictional data. Run only once on an authorised test library."""
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
import json
import sys
from time import perf_counter, sleep, time

import requests


def save(label, data):
    (folder / (label + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
    return data


def get(path):
    res = http.get(site + path, timeout=120)
    res.raise_for_status()
    return res.json()


def send(files, mode="concurrent"):
    fields = [("pattern", (name, text.encode(), "text/plain")) for name, text in files]
    start = perf_counter()
    res = http.post(site+"/check", files=fields, timeout=120,
                    data={"mode":mode,"reading":["lengths","starts","words"]})
    ms = round((perf_counter()-start)*1000,3)
    res.raise_for_status()
    return ms, res.json()["items"]


def observe():
    before = json.loads((folder/"manual.json").read_text())
    for _ in range(68):
        latest = get("/statistics")
        if latest["files"] > before["files"]:
            assert latest["runs"][0]["cause"]=="timer"
            assert latest["files"]==before["files"]+1
            assert latest["runs"][0]["added"]==1
            print("Timer", latest["runs"][0], latest["tokens"], latest["sentences"])
            save("timer", latest)
            return
        sleep(4)
    raise RuntimeError("Read /statistics again before making any changes.")


def scenario():
    meta = save("fast-clock",get("/health"))
    initial = save("empty",get("/statistics"))
    if initial["files"]:
        raise RuntimeError("Use an empty library.")
    if meta["platform"]=="Azure":
        assert meta["timer"]=="0 */2 * * * *"
        if time()%120>78:
            sleep(122-time()%120)
    samples=list(get("/samples").items())
    first=save("three",send(samples)[1])
    assert sum(x["tokens"] for x in first)==101
    again=save("cached",send([("copy-"+n,t) for n,t in samples])[1])
    assert all(r["origin"]=="Cached" for r in again)
    hem="Row 1: Cast on six stitches.\nRow 2: Knit across."
    pair=save("pair",send([("hem.txt",hem),("copy.txt",hem)])[1])
    assert pair[1]["origin"]=="Duplicate"
    repeat=save("renamed",send([("turned.txt",hem)])[1])
    assert repeat[0]["origin"]=="Cached" and pair[0]["digest"]==repeat[0]["digest"]
    r=http.post(site+"/rollup", headers={"X-Purl":"transfer"},timeout=130)
    if r.status_code!=200:
        raise RuntimeError(f"Transfer status {r.status_code}")
    report=save("manual",get("/statistics"))
    print("Manual", report,flush=True)
    assert report["files"]==4 and report["runs"][0]["cause"]=="manual"
    save("fifth",send([("cuff.txt","Row 1: Knit around.\nRow 2: Bind off loosely.")])[1])
    observe()


def benchmark():
    warm=list(get("/samples").items())
    warm.append(("hem.txt","Row 1: Cast on six stitches.\nRow 2: Knit across."))
    assert all(i["origin"]=="Cached" for i in send(warm)[1])
    experiments=[]
    for i, shade in enumerate(["oat","elm","sky","bay","ink","ash","fig"]):
        source=f"Use {shade} yarn.\nRow 1: Cast on twenty stitches. Turn.\nRow 2: Knit to the last stitch. Slip one."
        elapsed,first=send([(shade+".txt",source)])
        hit,copy=send([("new-name-"+shade+".txt",source)])
        assert first[0]["origin"]=="New" and copy[0]["origin"]=="Cached"
        assert all(first[0][k]==copy[0][k] for k in ("digest","readings","rows"))
        trial=dict(shade=shade,size=len(source.encode()),first=elapsed,cached=hit,
                   digest=first[0]["digest"])
        for mode in (["serial","concurrent"] if i%2==0 else ["concurrent","serial"]):
            ms,current=send(warm,mode)
            assert all(i["origin"]=="Cached" for i in current)
            trial[mode]=ms
        experiments.append(trial)
        result=dict(site=site,utc=datetime.now(timezone.utc).isoformat(),pairs=experiments,
                    medians={k:median(row[k] for row in experiments)
                             for k in ("first","cached","serial","concurrent")})
        save("trials",result)
    print(result["medians"])


if __name__=="__main__":
    site=sys.argv[1].rstrip("/")
    folder=Path(sys.argv[2])
    folder.mkdir(exist_ok=True,parents=True)
    http=requests.Session()
    {"scenario":scenario, "benchmark":benchmark, "observe":observe}[sys.argv[3]]()
