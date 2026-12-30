from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridgesum.io import DATA, write_jsonl

RAW, SPLITS = DATA / "raw", DATA / "splits"
IDS = Path(__file__).resolve().parent / "document_ids"

GR_REPO, GR_REV = "ccdv/govreport-summarization", "4e21184e01ae8017e2c036e180fe5e541fef60a0"
GR_SEED = 20261021
GR_SIZES = {"train": 1000, "validation": 500, "test": 300}
GR_MIN_SRC, GR_MAX_SRC, GR_MIN_REF = 1500, 20000, 100
PM_REPO, PM_REV = "ccdv/pubmed-summarization", "6b30a2cae59b11ed77cb19959bffccbbd18e1106"
PM_SEED, PM_N = 20261024, 300
PM_MIN_SRC, PM_MAX_SRC, PM_MIN_REF = 1000, 20000, 100
NEW_SEED, NEW_N = 20261102, 300
BS_REPO, BS_REV, BS_FILE = "FiscalNote/billsum", "3d8510441c06a3d9dfb32eb0d7f80151730bcc4f", "data/test-00000-of-00001.parquet"
MLS_REPO, MLS_REV, MLS_RELEASE = "allenai/multi_lexsum", "055f5fa5300a5fdefb5b691c4d6c1e58f485b379", "releases/v20230518"
ECT_GIT, ECT_COMMIT = "https://github.com/rajdeep345/ECTSum.git", "6909f1fc543104c1c60cf9de63e799f6620d1b0a"
MIN_REF = {"billsum": 100, "multilexsum": 100, "ectsum": 20}
EVAL = ["govreport", "pubmed", "billsum", "ectsum", "multilexsum"]
SEED_KEY = {"govreport": "test2", "pubmed": "pm_test", "billsum": "bs_test", "ectsum": "ect_test", "multilexsum": "mls_test"}


def fetch() -> None:
    from huggingface_hub import hf_hub_download, list_repo_files
    for repo, rev, splits, out in ((GR_REPO, GR_REV, ("train", "validation", "test"), RAW / "govreport"),
                                   (PM_REPO, PM_REV, ("test",), RAW / "pubmed")):
        out.mkdir(parents=True, exist_ok=True)
        for split in splits:
            local = out / f"{split}.parquet"
            if local.exists():
                continue
            files = sorted(f for f in list_repo_files(repo, repo_type="dataset", revision=rev) if f.startswith(f"document/{split}-"))
            df = pd.concat([pd.read_parquet(hf_hub_download(repo, f, repo_type="dataset", revision=rev)) for f in files])
            df.reset_index(drop=True).to_parquet(local)
            print(repo, split, len(df))
    hf_hub_download(BS_REPO, BS_FILE, repo_type="dataset", revision=BS_REV, local_dir=RAW / "billsum")
    for f in ("test.json", "sources.json"):
        hf_hub_download(MLS_REPO, f"{MLS_RELEASE}/{f}", repo_type="dataset", revision=MLS_REV, local_dir=RAW / "multi_lexsum")
    repo = RAW / "ectsum" / "repo"
    if not repo.exists():
        subprocess.run(["git", "clone", ECT_GIT, str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", ECT_COMMIT], check=True)


def sha1_prefix(text: str) -> str:
    return hashlib.sha1(text[:2000].encode()).hexdigest()


def row(doc_id, part, official, src, ref, index=None) -> dict:
    r = {"doc_id": doc_id, "partition": part, "official_split": official}
    if index is not None:
        r["official_index"] = int(index)
    return r | {"sha1_source_prefix": sha1_prefix(src), "source": src, "reference": ref,
                "source_words": len(src.split()), "reference_words": len(ref.split())}


def pubmed_text(t: str) -> str:
    t = re.sub(r"\s+([.,;:%?!)\]])", r"\1", str(t))
    t = re.sub(r"([(\[])\s+", r"\1", t)
    paras = []
    for para in t.split("\n"):
        para = re.sub(r"[ \t]+", " ", para).strip()
        if para:
            paras.append(re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), para))
    return "\n".join(paras)


def unwrap(t) -> str:
    return "\n\n".join(re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", str(t)) if p.strip())


def govreport_split(split: str) -> pd.DataFrame:
    df = pd.read_parquet(RAW / "govreport" / f"{split}.parquet")
    return pd.DataFrame({"source": df["report"].astype(str), "reference": df["summary"].astype(str)}).reset_index(drop=True)


def gr_eligible(df: pd.DataFrame, exclude: set) -> list:
    out = []
    for i, r in df.iterrows():
        sw, rw = len(r["source"].split()), len(r["reference"].split())
        h = sha1_prefix(r["source"])
        if GR_MIN_SRC <= sw <= GR_MAX_SRC and rw >= GR_MIN_REF and h not in exclude:
            out.append((i, h))
    return out


def sample_govreport() -> dict:
    info, seen = {}, set()
    for part, n in GR_SIZES.items():
        df = govreport_split(part)
        elig = gr_eligible(df, seen)
        chosen = random.Random(f"{GR_SEED}|{part}").sample(elig, n)
        rows = []
        for i, h in chosen:
            seen.add(h)
            rows.append(row(f"govreport-{part}-{i}", part, part, df.iloc[i]["source"], df.iloc[i]["reference"], i))
        write_jsonl(SPLITS / f"{part}.jsonl", rows)
        info[part] = {"eligible": len(elig), "sampled": n}
    df = govreport_split("test")
    elig = gr_eligible(df, seen)
    chosen = random.Random(f"{GR_SEED}|{SEED_KEY['govreport']}").sample(elig, 300)
    write_jsonl(SPLITS / "govreport.jsonl", [row(f"govreport-test-{i}", "govreport", "test", df.iloc[i]["source"], df.iloc[i]["reference"], i)
                                         for i, _ in chosen])
    info["govreport"] = {"eligible_unused": len(elig), "sampled": 300}
    return info


def sample_pubmed() -> dict:
    df = pd.read_parquet(RAW / "pubmed" / "test.parquet")
    elig = [i for i, r in df.iterrows() if PM_MIN_SRC <= len(str(r["article"]).split()) <= PM_MAX_SRC
            and len(str(r["abstract"]).split()) >= PM_MIN_REF]
    chosen = random.Random(f"{PM_SEED}|{SEED_KEY['pubmed']}").sample(elig, PM_N)
    write_jsonl(SPLITS / "pubmed.jsonl", [row(f"pm-test-{i}", "pubmed", "test", pubmed_text(df.iloc[i]["article"]),
                                               pubmed_text(df.iloc[i]["abstract"]), i) for i in chosen])
    return {"pubmed": {"eligible": len(elig), "sampled": PM_N}}


def billsum() -> list:
    df = pd.read_parquet(RAW / "billsum" / BS_FILE)
    return [(f"bs-test-{i}", unwrap(r.text), unwrap(r.summary)) for i, r in df.iterrows()]


def multi_lexsum() -> list:
    p = RAW / "multi_lexsum" / MLS_RELEASE
    src = json.loads((p / "sources.json").read_text())
    out = []
    for line in (p / "test.json").read_text().split("\n"):
        if not line.strip():
            continue
        c = json.loads(line)
        if c.get("summary/long"):
            docs = [unwrap(src[d]["doc_text"]) for d in c["case_documents"] if d in src]
            out.append((f"mls-{c['case_id']}", "\n\n".join(docs), unwrap(c["summary/long"])))
    return out


def ectsum() -> list:
    p = RAW / "ectsum" / "repo" / "data" / "final" / "test"
    return [(f"ect-{f.stem}", f.read_text().strip(), " ".join((p / "gt_summaries" / f.name).read_text().split()))
            for f in sorted((p / "ects").glob("*.txt"))]


def sample_heldout() -> dict:
    info = {}
    for part, load in (("billsum", billsum), ("multilexsum", multi_lexsum), ("ectsum", ectsum)):
        rows = load()
        elig = [r for r in rows if 1000 <= len(r[1].split()) <= 20000 and len(r[2].split()) >= MIN_REF[part]]
        chosen = random.Random(f"{NEW_SEED}|{SEED_KEY[part]}").sample(elig, NEW_N)
        write_jsonl(SPLITS / f"{part}.jsonl", [row(d, part, "test", s, r) for d, s, r in chosen])
        info[part] = {"official_test": len(rows), "eligible": len(elig), "sampled": NEW_N}
    return info


def sample() -> None:
    SPLITS.mkdir(parents=True, exist_ok=True)
    info = sample_govreport() | sample_pubmed() | sample_heldout()
    (SPLITS / "manifest.json").write_text(json.dumps(info, indent=1) + "\n")
    for k, v in info.items():
        print(k, v)


def check() -> bool:
    ok = True
    for part in EVAL:
        got = [json.loads(l)["doc_id"] for l in (SPLITS / f"{part}.jsonl").read_text(encoding="utf-8").split("\n") if l.strip()]
        want = (IDS / f"{part}.txt").read_text().split()
        same = got == want
        ok &= same
        print(f"{part}: {len(got)} documents, {'identical to' if same else 'DIFFERENT from'} data/document_ids/{part}.txt")
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("fetch", "all"):
        fetch()
    if cmd in ("sample", "all"):
        sample()
    if cmd in ("check", "all"):
        sys.exit(0 if check() else 1)
