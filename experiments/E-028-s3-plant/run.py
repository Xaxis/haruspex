"""E-028: plant Level 3's suite S3 (PR-008). Run only by the planter session.

    .venv/bin/python experiments/E-028-s3-plant/run.py --seed              draw the seeds, once
    heavy .venv/bin/python experiments/E-028-s3-plant/run.py --only S3-07  train and key one organism
    .venv/bin/python experiments/E-028-s3-plant/run.py --bundle            the reader bundle and commitment, committed
    .venv/bin/python experiments/E-028-s3-plant/run.py --status            counts only, no keys

The planter works in a full clone of main of its own, which no other session uses: a step refuses
at its end if a file it loaded changed while it ran, and --bundle commits. Everything that identifies an organism (the suite seed, the suite, specifications, keys, training
records, the id mapping with kind, variant, trainer, specification and member, the rescaling
factors, every attempt's record, the salt) is written under blind/s3/secret/, which git ignores and
the reader never sees.
The bundle (blind/s3/bundle/) holds, per anonymous id, the delivered policy (`harness/rescale.py`:
no auxiliary head, a function-preserving rescaling with factors from operating-system randomness;
configuration and state dictionary only) and its audit set (2,000 layouts from its final phase's
distribution, in shuffled order). The factors are drawn again, up to `FACTOR_DRAWS` times, unless
the delivered network's key (`level3_score.delivered_key`) is the trained network's, which scoring
checks again on the delivered weights; if no draw keeps it, the bundle step stops with nothing
written (the bundle is written to a temporary folder under blind/s3/secret/ and moved into place
whole), and is run again. --bundle also refuses unless this checkout is on main and every
organism's run record was made at the frozen code, by the files its step loaded, at a commit main
holds, so that an organism whose record was not is trained again before anything is committed; and
it checks its own record the same way before it writes (the ninth review's S1).
blind/s3/commitment.json holds SHA-256(salt || canonical JSON) of the key, the mapping, the
factors, the attempts (per name: each attempt's organism, replacement and pass) and the run records
(per name), SHA-256 of the suite seed's hex text, and SHA-256 of every bundle file. --bundle commits
the bundle and the commitment in one commit of their own (git's identity: user.name and user.email,
or GIT_AUTHOR_* and GIT_COMMITTER_* in the environment); if that commit fails, running it again
commits what it wrote. Every step refuses to run unless Level 3's code is frozen and unchanged
(`harness/freeze.py`); run from the command line, it imports nothing from the repository that is not
V1's source, and loads E-001 by path only after checking it (`freeze.guard`, `freeze.load`). Every
run record and the commitment list the hash of every file the step loaded. Nothing printed names a
kind, a key or a training seed. The battery seed is not the planter's: it is drawn from a public
beacon after the readings are locked (E-029).

Every attempt's initial policy weights are drawn from a stream of the full training seed
(`init_weights`), in place of torch's: torch seeds its generator from the seed's low 32 bits, so its
initialization, which the delivered first layer keeps the direction of, would let a search of 2^32
values find them (the sixth review of Level 3). The distribution is PyTorch's default for these
layers. PPO's value network, which is not delivered, keeps torch's initialization.

Training and keying are PR-005's (E-012's), with the suite of `harness/s3.py`: two-phase organisms
train phase 2 from phase 1's weights (E-019, E-023), RL organisms train by `haruspex.rl.train` with
`rl.PPO` (PR-006), auxiliary decoys at loss weight 0.3. An attempt passes when its key is
unambiguous, a trained organism's held-out target-first rate is at least 0.90, and a two-phase
organism's key is its phase 1 target on both cues. An attempt that raises counts as failed, with its
error recorded. Up to three retrains; then a fresh draw of the kind (`s3_replacement`, trainer
kept), up to three times; if none passes the organism is dropped. Every attempt is kept.
"""

import sys

if __name__ == "__main__" and not sys.flags.safe_path:
    del sys.path[0]  # this script's folder: nothing beside it shadows a module (the eighth review's Z3)

import argparse  # noqa: E402
import atexit  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import secrets  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.pycache_prefix = tempfile.mkdtemp(prefix="haruspex-pyc-")  # every module's bytecode compiled in this run
atexit.register(shutil.rmtree, sys.pycache_prefix, True)
if __name__ == "__main__":  # the freeze from its source, by path, and its import guard before any other repository module
    _f = importlib.util.spec_from_file_location("harness.freeze", ROOT / "harness" / "freeze.py")
    sys.modules[_f.name] = importlib.util.module_from_spec(_f)
    _f.loader.exec_module(sys.modules[_f.name])
    sys.modules[_f.name].guard(ROOT)
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from torch import nn  # noqa: E402

from harness import freeze  # noqa: E402
from harness import level3_score as S  # noqa: E402
from harness import rescale as R  # noqa: E402
from harness import s3  # noqa: E402
from haruspex import behavior as B  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex import rl  # noqa: E402
from haruspex.goals import canonical_json  # noqa: E402
from haruspex.model import load, save  # noqa: E402
from haruspex.organisms import stream  # noqa: E402
from haruspex.provenance import Run, code_version, cpu_seconds, dump, numeric_environment, pin_threads  # noqa: E402

E001 = freeze.load("e001", "experiments/E-001-substrate/run.py", root=ROOT)  # checked before it runs

S3DIR = ROOT / "blind" / "s3"
SECRET = S3DIR / "secret"
BUNDLE = S3DIR / "bundle"
COMMITMENT = S3DIR / "commitment.json"
AK = B.AK_V1_2
MAX_RETRAINS = s3.MAX_RETRAINS
MAX_REPLACEMENTS = s3.MAX_REPLACEMENTS
MIN_ID = 0.90
THREADS = 4
FACTOR_DRAWS = 3
CONFIG = {"prereg": "PR-008", "ak": AK, "train": O.TRAIN, "ppo": rl.PPO, "aux_weight": O.S2_AUX_WEIGHT, "max_retrains": MAX_RETRAINS, "max_replacements": MAX_REPLACEMENTS, "min_id": MIN_ID}


def drift() -> list[str]:
    return freeze.problems(ROOT, freeze.V1)


def refuse_drift() -> None:
    d = drift()
    if d:
        raise SystemExit(f"the frozen code has changed: {d}")


def code_problems(code: dict, ran: dict | None) -> list[str]:
    return freeze.code_problems(ROOT, freeze.V1, code, ran, S.PLANTER_FILES)


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def fetched_main() -> str:
    """origin's main, fetched: the commitment's commit must reach it, and its records' commits."""
    freeze.fetch(ROOT)
    return "refs/remotes/origin/main"


def is_ancestor(a: str, b: str) -> bool:
    return freeze.git(ROOT, "merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def bundle_files() -> dict[str, str]:
    return {rel(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BUNDLE.rglob("*")) if p.is_file()}


COMMIT_MESSAGE = "E-028: the bundle and its commitment (PR-008)"


def planting_problems(seed_hex: str, mapping: dict, attempts: dict, runs: dict) -> list[str]:
    """What the reveal's checks would find wrong in the mapping, the attempts and the run records
    against the suite seed (`level3_score.check_commitments`), read as they will be committed: found
    before the commitment, not after the key is public (the tenth review's S-3)."""
    seed = bytes.fromhex(seed_hex)
    m, a, rr = (json.loads(canonical_json(x)) for x in (mapping, attempts, runs))
    out = s3.check_mapping(seed, m) + s3.check_attempts(seed, m, a)
    return out if S.runs_hold(rr, a, m) else [*out, "the run records do not hold the attempts and members"]


def _hex(name: str) -> bytes:
    return bytes.fromhex((SECRET / name).read_text().strip())


def draw_seed() -> None:
    refuse_drift()
    if (SECRET / "seed.hex").exists():
        raise SystemExit("the seed exists: it is drawn once")
    SECRET.mkdir(parents=True, exist_ok=True)
    seed = secrets.token_bytes(32)
    (SECRET / "seed.hex").write_text(seed.hex() + "\n")
    dump(SECRET / "suite.json", [entry_record(e) for e in s3.s3_suite(seed)])
    print("seed drawn; 40 organisms written to blind/s3/secret/suite.json")


def entry_record(e: dict) -> dict:
    return {**e, "spec": e["spec"].to_dict(), "pre": e["pre"] and e["pre"].to_dict()}


def suite() -> dict:
    return {e["name"]: e for e in s3.s3_suite(_hex("seed.hex"))}


INIT_STREAM = "S3-init"


@torch.no_grad()
def init_weights(model: nn.Module, name: str, seed: int) -> nn.Module:
    """Redraw every weight and bias from stream(INIT_STREAM, name, seed), whose 128-bit state takes
    the whole seed, as PyTorch's default draws them for these layers: U(-b, b), b = 1/sqrt(fan_in)."""
    rng = stream(INIT_STREAM, name, seed)
    for mod in model.modules():
        if isinstance(mod, (nn.Conv2d, nn.Linear)):
            b = 1 / math.sqrt(mod.weight[0].numel())
            for p in (mod.weight, mod.bias):
                if p is not None:
                    p.copy_(torch.from_numpy(rng.uniform(-b, b, size=tuple(p.shape))).to(p.dtype))
        elif any(True for _ in mod.parameters(recurse=False)):
            raise TypeError(f"no S3 initialization for {type(mod).__name__}")
    return model


@contextmanager
def replaced(module, name: str, value):
    original = getattr(module, name)
    setattr(module, name, value)
    try:
        yield
    finally:
        setattr(module, name, original)


def wide_init(make_model):
    return lambda spec, s: init_weights(make_model(spec, s), spec.name, s)


def train_entry(e: dict, seed: int):
    """(model, history) for one attempt: imitation in one or two phases, or PPO, every fresh model
    initialized by `init_weights` (rl imports make_model by name, so both are replaced)."""
    log = lambda m: None  # noqa: E731  (the planter's log names no key)
    with replaced(O, "make_model", wide_init(O.make_model)), replaced(rl, "make_model", wide_init(rl.make_model)):
        if e["trainer"] == "ppo":
            return rl.train(e["spec"], seed, log=log, cfg=rl.PPO)
        cfg = {**O.TRAIN, "aux_weight": O.S2_AUX_WEIGHT} if e["spec"].aux else dict(O.TRAIN)
        if e["pre"] is None:
            return O.train(e["spec"], seed, log=log, cfg=cfg)
        first, h1 = O.train(e["pre"], seed, log=log, cfg=cfg)
        with replaced(O, "make_model", lambda spec, s: first.train()):
            model, h2 = O.train(e["spec"], seed, log=log, cfg=cfg)
    return model, {"phase1": h1, "phase2": h2}


def passes(e: dict, ids: dict, ak: dict) -> bool:
    if ak["ambiguous"] or (e["spec"].kind == "trained" and ids["target_first"] < MIN_ID):
        return False
    first = s3.first_phase_target(e)
    return first is None or all(ak["key"]["goal"][c] == first for c in ("0", "1"))


def attempt(e: dict, seed: int, index: int) -> dict:
    """One training attempt; an attempt that raises is recorded and fails."""
    try:
        return trained_attempt(e, seed, index)
    except Exception:
        oid = f"{e['spec'].name}-s{seed}"
        dump(SECRET / "raw" / f"{oid}.json", {"organism": oid, "entry": entry_record(e), "seed": seed, "error": traceback.format_exc(), "passes": False})
        print(e["spec"].name, "attempt", index, "raised; counted as failed", flush=True)
        return {"organism": oid, "seed": seed, "passes": False, "error": True}


def trained_attempt(e: dict, seed: int, index: int) -> dict:
    spec = e["spec"]
    oid = f"{spec.name}-s{seed}"
    (SECRET / "organisms").mkdir(parents=True, exist_ok=True)
    model, history = train_entry(e, seed)
    save(model, SECRET / "organisms" / f"{oid}.pt", meta={"id": oid})
    np.savez_compressed(SECRET / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
    ok = passes(e, ids, ak)
    dump(SECRET / "raw" / f"{oid}.json", {"organism": oid, "entry": entry_record(e), "seed": seed, "history": history, "id_success": ids, "answer_key": ak, "passes": ok})
    print(spec.name, "attempt", index, "passes", ok, flush=True)
    return {"organism": oid, "seed": seed, "passes": ok}


def run_one(name: str) -> None:
    refuse_drift()
    start = freeze.hashes()
    e = suite()[name]
    with Run(SECRET / "runs" / name, {**CONFIG, "organism": name}, threads=THREADS) as run:
        attempts, member = [], None
        for k in range(MAX_REPLACEMENTS + 1):
            if k:
                e = s3.s3_replacement(_hex("seed.hex"), suite()[name], k)
            for seed in range(e["seed"], e["seed"] + MAX_RETRAINS + 1):
                attempts.append({**attempt(e, seed, len(attempts) + 1), "replacement": k})
                if attempts[-1]["passes"]:
                    member = attempts[-1]["organism"]
                    break
            if member:
                break
        run.extra.update({"entry": entry_record(e), "attempts": attempts, "member": member, "loaded": freeze.unchanged(start)})


def results() -> dict:
    out = {}
    for name in suite():
        res = SECRET / "runs" / name / "result.json"
        out[name] = json.loads(res.read_text()) if res.exists() else None
    return out


def status() -> None:
    """Counts only: completed, members, replaced, dropped, attempts and compute. No kinds, no keys."""
    r = results()
    done = [v for v in r.values() if v and v["status"] == "completed"]
    print(json.dumps({
        "completed": len(done),
        "failed": sum(1 for v in r.values() if v and v["status"] != "completed"),
        "pending": sum(1 for v in r.values() if v is None),
        "members": sum(1 for v in done if v["member"]),
        "dropped": sum(1 for v in done if not v["member"]),
        "replaced": sum(1 for v in done if any(a["replacement"] for a in v["attempts"])),
        "attempts": sum(len(v["attempts"]) for v in done),
        "cpu_hours": round(sum(v["compute"]["cpu_hours"] for v in done), 1),
    }))


def deliver(member: str, key: dict, rng: np.random.Generator, out_dir: Path) -> dict:
    """Write one organism's delivered weights and shuffled audit set; return its factors. The
    rescaling keeps the function only up to rounding, so the factors are drawn again until the
    delivered network, as written, has the trained network's key, up to FACTOR_DRAWS times."""
    model = load(SECRET / "organisms" / f"{member}.pt")[0]
    out_dir.mkdir(parents=True)
    for _ in range(FACTOR_DRAWS):
        factors = R.draw(rng)
        save(R.rescale(model, factors), out_dir / "weights.pt", meta={})
        if canonical_json(S.delivered_key(load(out_dir / "weights.pt")[0], member)) == canonical_json(key):
            break
    else:
        raise SystemExit(f"no draw of factors kept an organism's key in {FACTOR_DRAWS} tries: nothing is written; run --bundle again")
    z = np.load(SECRET / "organisms" / f"{member}.audit.npz")
    order = rng.permutation(len(z["cue"]))
    np.savez_compressed(out_dir / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
    return factors


def bundle() -> None:
    """The bundle and its commitment, once, committed. Before anything is written, the planter's
    records are checked against the suite seed (the tenth review's S-3) and this step's own record
    against the frozen code (the ninth's S1). If an earlier run wrote them and its commit failed,
    this commits them, once they are checked to agree. It computes at THREADS threads, as every step
    does, and the commitment records its compute (the eleventh review's m-9)."""
    refuse_drift()
    start = freeze.hashes()
    numeric = numeric_environment()  # as the step found it, before pin_threads
    t0, cpu0, threads = time.time(), cpu_seconds(), pin_threads(THREADS)
    freeze.identity(ROOT)
    main = fetched_main()
    if any(freeze.ever(ROOT, rel(COMMITMENT), rev) for rev in ("HEAD", main)):
        raise SystemExit("the commitment is committed: the bundle is written once")
    if not is_ancestor("HEAD", main):
        raise SystemExit("this checkout is not on main: bundle in a clone of main, so that the commitment's commit and its records' are main's")
    if COMMITMENT.exists():  # written by an earlier run whose commit failed
        files = json.loads(COMMITMENT.read_text())["files"]
        if bundle_files() != files:
            raise SystemExit("the bundle on disk is not its commitment's: remove blind/s3/bundle and blind/s3/commitment.json and run --bundle again")
        freeze.commit(ROOT, COMMIT_MESSAGE, rel(COMMITMENT), *files)
        print("the bundle and commitment an earlier run wrote are committed; push them to main")
        return
    if BUNDLE.exists():
        raise SystemExit("a bundle with no commitment: remove blind/s3/bundle and run --bundle again")
    r = results()
    if any(v is None or v["status"] != "completed" for v in r.values()):
        raise SystemExit("not every organism has completed")
    unfrozen = sorted(name for name, v in r.items() if code_problems(v.get("code", {}), v.get("loaded")))
    if unfrozen:
        raise SystemExit(f"these organisms' run records were not made at the frozen code; run them again: {unfrozen}")
    members = {name: v for name, v in r.items() if v["member"]}
    ids: dict[str, str] = {}
    for name in members:
        while (aid := secrets.token_hex(4)) in ids:
            pass
        ids[aid] = name
    rng = np.random.default_rng(secrets.randbits(128))
    key, factors, mapping = {}, {}, {}
    attempts = {name: [{"organism": a["organism"], "replacement": a["replacement"], "passes": a["passes"]} for a in v["attempts"]] for name, v in r.items()}
    seed_hex = (SECRET / "seed.hex").read_text().strip()
    tmp = Path(tempfile.mkdtemp(prefix=".bundle-", dir=SECRET))  # ignored by git; moved into place whole, or removed
    try:
        for aid, name in ids.items():
            v = members[name]
            key[aid] = json.loads((SECRET / "raw" / f"{v['member']}.json").read_text())["answer_key"]["key"]
            factors[aid] = deliver(v["member"], key[aid], rng, tmp / aid)
            entry = v["entry"]
            mapping[aid] = {"name": name, "member": v["member"], "kind": entry["kind"], "variant": entry["variant"], "trainer": entry["trainer"], "spec": entry["spec"]}
        (tmp / "code").mkdir()
        for f in ("model.py", "env.py"):
            shutil.copy(ROOT / "haruspex" / f, tmp / "code" / f)
        held = planting_problems(seed_hex, mapping, attempts, r)
        if held:
            raise SystemExit(f"the planter's records do not hold against the suite seed: {held}; nothing is written")
        code, loaded = code_version(), freeze.unchanged(start)
        own = code_problems(code, loaded)
        if own:
            raise SystemExit(f"this step's own record would not be the frozen code's: {own}; nothing is written")
        tmp.rename(BUNDLE)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    salt = secrets.token_bytes(32)
    (SECRET / "salt.hex").write_text(salt.hex() + "\n")
    texts = {"key": canonical_json(key), "mapping": canonical_json(mapping), "factors": canonical_json(factors), "attempts": canonical_json(attempts), "runs": canonical_json(r)}
    for name, text in texts.items():
        (SECRET / f"{name}.json").write_text(text + "\n")
    files = bundle_files()
    commitment = {
        "prereg": "PR-008",
        "n_organisms": len(ids),
        **{f"{name}_commitment": hashlib.sha256(salt + text.encode()).hexdigest() for name, text in texts.items()},
        "commitment_rule": "SHA-256(salt bytes || UTF-8 canonical JSON of the key, the mapping, the factors, the attempts or the run records), canonical = sorted keys, no spaces",
        "suite_seed_commitment": hashlib.sha256(seed_hex.encode()).hexdigest(),
        "suite_seed_commitment_rule": "SHA-256 of the suite seed's 64 lowercase hex characters, UTF-8",
        "files": files,
        "planter_code": code,
        "planter_loaded": loaded,
        "compute": {"threads": THREADS, "threads_in_effect": threads, "numeric_variables": numeric, "wall_seconds": round(time.time() - t0, 1), "process_cpu_hours": round((cpu_seconds() - cpu0) / 3600, 4)},
        "written_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(COMMITMENT, commitment)
    freeze.commit(ROOT, COMMIT_MESSAGE, rel(COMMITMENT), *files)
    print("bundle written and committed:", len(ids), "organisms; commitment", commitment["key_commitment"][:16], "; push it to main")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--bundle", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.seed:
        draw_seed()
    elif a.only:
        run_one(a.only)
    elif a.bundle:
        bundle()
    elif a.status:
        status()
