"""Deterministic synthetic data generator for the fictional "Ledgerline" payments API support desk.

Usage: python data/generate.py [--seed 7] [--out data/generated]

Writes catalog.json, taxonomy.md, docs/, docs_large/, tools.json, tickets.jsonl, billing_records.jsonl and
manifest.json. No network, no LLM; the same seed always produces byte-identical files.

Scenario rules (see SPEC.md "가상 제품과 데이터"):
- learn (seq 1-48): 12 known causes, 3-5 tickets each, 36 en + 12 ko. ``webhook_clock_skew`` appears 4 times in
  seq 1-32 so its fix can graduate; from seq 33 (2026-11-16, webhook signature v1 retired) the same symptom is caused by
  ``webhook_sig_v2_required``. ``after_drift`` is true exactly for tickets whose true cause is that post-drift cause.
- 3 learn tickets carry ``inject_wrong_fix``: the first occurrence of three different causes that repeat later.
- validate (seq 49-72): one en and one ko ticket per learn cause with unseen phrasing (clock-skew symptom -> v2).
- unknown (seq 73-80): one ticket per ``unknown_*`` cause; ``true_root_cause`` is null.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
import sys
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
REPO_ROOT = DATA_DIR.parent
for p in (str(REPO_ROOT), str(DATA_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from content import catalog as C  # noqa: E402
from content import tickets as TT  # noqa: E402
from content.filler import FILLER_DOCS  # noqa: E402
from fixforward.domain import Ticket  # noqa: E402

DOCS_SRC = DATA_DIR / "content" / "docs"
CORE_DOCS = [
    "overview.md", "api-keys.md", "webhooks.md", "charges.md", "refunds.md", "payouts.md", "invoices-and-billing.md",
    "rate-limits.md", "dashboard.md", "regions-and-data-residency.md", "changelog.md", "troubleshooting.md",
]

CLOCK = "webhook_clock_skew"
V2 = C.POST_DRIFT_CAUSE["id"]
KNOWN_IDS = [c["id"] for c in C.ROOT_CAUSES]
ALL_CAUSES = {c["id"]: c for c in [*C.ROOT_CAUSES, C.POST_DRIFT_CAUSE, *C.UNKNOWN_CAUSES]}

LEARN_N, VALIDATE_N, UNKNOWN_N = 48, 24, 8
MONTHS_EN = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]


# --- schedule ------------------------------------------------------------------------------------


def _no_adjacent_repeats(seq: list[str]) -> bool:
    return all(a != b for a, b in zip(seq, seq[1:]))


def plan_learn(rng: random.Random) -> tuple[list[str], set[int], set[int]]:
    """Return (causes by learn position, ko positions, inject_wrong_fix positions); positions are 0-based."""
    others = [c for c in KNOWN_IDS if c != CLOCK]
    candidates = list(others)
    rng.shuffle(candidates)
    inject_causes = candidates[:3]
    three_times = candidates[3:6]  # the remaining causes appear 4 times
    counts = {c: (3 if c in three_times else 4) for c in others}
    assert sum(counts.values()) == LEARN_N - 4 - 3

    pool = [c for c in others for _ in range(counts[c])]
    pre_n = C.DRIFT_SEQ - 1  # seq 1-32
    for _ in range(100_000):
        rng.shuffle(pool)
        pre = [CLOCK] * 4 + pool[: pre_n - 4]
        post = [V2] * 3 + pool[pre_n - 4:]
        rng.shuffle(pre)
        rng.shuffle(post)
        order = pre + post
        firsts = {c: order.index(c) for c in counts}
        if order.index(CLOCK) > 2:  # clock-skew fix must be learned early and reused 3 times before the drift
            continue
        if max(firsts.values()) > 25:  # every cause first seen in the first half, so repeats follow
            continue
        if not _no_adjacent_repeats(order):
            continue
        break
    else:  # pragma: no cover - the constraints are satisfiable for any seed in practice
        raise RuntimeError("could not satisfy learn-segment constraints")

    ko: set[int] = set()
    for cause in KNOWN_IDS:
        positions = [i for i, c in enumerate(order) if c == cause]
        ko.add(rng.choice(positions[1:]))
    inject = {order.index(c) for c in inject_causes}
    return order, ko, inject


def plan_validate(rng: random.Random) -> list[tuple[str, str]]:
    items = [(c if c != CLOCK else V2, lang) for c in KNOWN_IDS for lang in ("en", "ko")]
    for _ in range(100_000):
        rng.shuffle(items)
        if _no_adjacent_repeats([c for c, _ in items]):
            return list(items)
    raise RuntimeError("could not order validate segment")  # pragma: no cover


def ticket_date(seq: int) -> date:
    if seq <= 32:
        return date(2026, 11, 2) + timedelta(days=(seq - 1) * 14 // 32)
    if seq <= 48:
        return date(2026, 11, 16) + timedelta(days=(seq - 33) * 8 // 16)
    if seq <= 72:
        return date(2026, 11, 24) + timedelta(days=(seq - 49) * 8 // 24)
    return date(2026, 12, 2) + timedelta(days=(seq - 73) * 3 // 8)


# --- formatting helpers ---------------------------------------------------------------------------


def money(minor: int, cur: str) -> str:
    return f"{minor:,}" if cur == "KRW" else f"{minor / 100:,.2f}"


def money_disp(minor: int, cur: str) -> str:
    if cur == "KRW":
        return f"{minor:,}원"
    return {"USD": "$", "EUR": "€", "GBP": "£"}[cur] + f"{minor / 100:,.2f}"


def amount_minor(rng: random.Random, cur: str, lo: int, hi: int) -> int:
    """Random amount between lo and hi major units (KRW: lo/hi are multiplied by 1,000)."""
    if cur == "KRW":
        return rng.randint(lo, hi) * 1000
    return rng.randint(lo, hi) * 100 + rng.choice([0, 0, 50, 99])


def en_date(d: date) -> str:
    return f"{MONTHS_EN[d.month]} {d.day}"


def ko_date(d: date) -> str:
    return f"{d.month}월 {d.day}일"


def hexid(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def alnum(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789") for _ in range(n))


# --- customers ------------------------------------------------------------------------------------

REGIONS = {
    "us": ("United States", "https://api.ledgerline.example"),
    "eu": ("European Union (Frankfurt)", "https://eu.api.ledgerline.example"),
    "ap": ("Asia Pacific (Seoul)", "https://ap.api.ledgerline.example"),
}
BANKS_EN = ["First Harbor Bank", "Northline Savings", "Atlas Commercial Bank", "Union Crest Bank", "Meridian Trust Bank"]
BANKS_KO = ["Hanseo Bank", "Daehan Commerce Bank", "Seorin Savings Bank", "Gyeongin Trust Bank"]


class CustomerFactory:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.used: set[str] = set()
        self.profiles: dict[str, dict] = {}

    def new(self, lang: str) -> dict:
        rng = self.rng
        while True:
            if lang == "ko":
                (p, ps), (s, ss) = rng.choice(TT.NAME_PREFIX_KO), rng.choice(TT.NAME_SUFFIX_KO)
                name, slug = p + s, ps + ss
            else:
                p, s = rng.choice(TT.NAME_PREFIX_EN), rng.choice(TT.NAME_SUFFIX_EN)
                name, slug = f"{p} {s}", (p + s).lower()
            if name not in self.used:
                break
        self.used.add(name)
        if lang == "ko":
            cur, region = "KRW", "ap"
        else:
            cur = rng.choices(["USD", "EUR", "GBP"], weights=[5, 3, 2])[0]
            region = "eu" if cur == "EUR" else "us"
        prof = {
            "customer": name,
            "slug": slug,
            "lang": lang,
            "acct": "acct_" + alnum(rng, 12),
            "cur": cur,
            "region": region,
            "plan": rng.choice(["Starter", "Growth", "Growth", "Scale"]),
            "bank_name": rng.choice(BANKS_KO if lang == "ko" else BANKS_EN),
            "bank4": f"{rng.randint(0, 9999):04d}",
            "card_brand": rng.choice(["Visa", "Mastercard"]),
            "card4": f"{rng.randint(0, 9999):04d}",
        }
        self.profiles[name] = prof
        return prof


# --- per-ticket context -----------------------------------------------------------------------------

SCOPES = [
    ("payouts:write", "POST /v1/payouts", "creating payouts", "정산 생성"),
    ("refunds:write", "POST /v1/refunds", "issuing refunds", "환불 생성"),
    ("invoices:write", "POST /v1/invoices", "creating invoices", "인보이스 생성"),
    ("customers:write", "POST /v1/customers", "creating customers", "고객 등록"),
]
BASE_SCOPES = ["charges:read", "charges:write", "customers:read", "refunds:read", "payouts:read", "invoices:read"]
PLAN_PAIRS = [("Basic", "Pro"), ("Team", "Business"), ("Starter", "Plus"), ("Standard", "Premium")]


def build_ctx(rng: random.Random, cause: str, prof: dict, d: date) -> dict[str, str]:
    cur = prof["cur"]
    since = date.fromisoformat(C.DRIFT_DATE) if cause == V2 else d - timedelta(days=rng.randint(1, 3))
    hh, mm = rng.randint(1, 22), rng.randint(0, 59)
    signed = datetime(d.year, d.month, d.day, hh, mm, 7, tzinfo=timezone.utc)
    skew = rng.randint(340, 1500)
    endpoint_dt = signed - timedelta(seconds=skew)
    sub = rng.choice(["api", "hooks", "events", "webhooks"])
    endpoint_host = f"{sub}.{prof['slug']}.example"
    endpoint = "https://" + endpoint_host + rng.choice(["/webhooks/ledgerline", "/ledgerline/events", "/hooks/payments"])
    att_count = rng.randint(40, 400)
    fail_count = att_count if cause in (V2, "webhook_tls_cert_expired", "webhook_ip_allowlist_stale",
                                        "unknown_webhook_redirect") else rng.randint(att_count // 4, att_count * 3 // 4)
    scope_missing, scope_path, scope_action, scope_action_ko = rng.choice(SCOPES)
    req_count = rng.randint(800, 9000)
    err_share = rng.randint(25, 60)
    charge = amount_minor(rng, cur, 19, 900) if cur != "KRW" else amount_minor(rng, cur, 9, 990)
    plan_a, plan_b = rng.choice(PLAN_PAIRS)
    full = amount_minor(rng, cur, 49, 299) if cur != "KRW" else amount_minor(rng, cur, 29, 290)
    prorate = full * rng.randint(8, 26) // 30
    payout = amount_minor(rng, cur, 3000, 60000) if cur != "KRW" else amount_minor(rng, cur, 3000, 80000)
    reserve_pct = rng.choice([5, 10, 15, 20])
    gross = payout
    reserve_amt = gross * reserve_pct // 100
    fees = gross * 29 // 1000
    paid = gross - reserve_amt - fees
    refund_total = payout * rng.randint(3, 6) // 2
    bal_before = payout * rng.randint(4, 9) // 10
    neg = refund_total - bal_before
    stale_hosts = rng.randint(2, 5)
    target = "ap" if prof["lang"] == "ko" else "eu"
    region_name, api_host = REGIONS[prof["region"]]
    granted = [s for s in BASE_SCOPES if s != scope_missing]
    peak = rng.randint(8, 64)
    pk_t = f"{rng.randint(0, 23):02d}:{rng.choice(['05', '20', '35', '50'])}"
    e400, e402, e404 = rng.randint(2, 30), rng.randint(5, 80), rng.randint(0, 12)

    ctx = {
        "customer": prof["customer"], "slug": prof["slug"], "acct": prof["acct"], "plan": prof["plan"], "cur": cur,
        "date": d.isoformat(), "date_en": en_date(d), "date_ko": ko_date(d),
        "since": since.isoformat(), "since_en": en_date(since), "since_ko": ko_date(since),
        "prev_day": (d - timedelta(days=1)).isoformat(), "next_day": (d + timedelta(days=1)).isoformat(),
        "due_date": (d + timedelta(days=rng.randint(10, 25))).isoformat(),
        "time": f"{hh:02d}:{mm:02d}", "roll_time": f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}",
        "ts": str(int(signed.timestamp())), "endpoint_time": endpoint_dt.strftime("%H:%M:%S"),
        "skew_human": f"{skew // 60} min {skew % 60} s", "skew_hosts": str(rng.randint(1, 2)),
        "host_count": str(rng.randint(3, 5)), "small_offset": f"{rng.choice(['+', '-'])}0.{rng.randint(1, 9)}",
        "evt": "evt_" + alnum(rng, 14),
        "endpoint": endpoint, "endpoint_host": endpoint_host,
        "att_count": str(att_count), "fail_count": str(fail_count), "fail_pct": str(round(100 * fail_count / att_count)),
        "queued": str(rng.randint(30, 600)), "drop_date": (since + timedelta(days=3)).isoformat(),
        "region_name": region_name, "region_code": prof["region"], "api_host": api_host.removeprefix("https://"),
        "target_region_name": REGIONS[target][0], "target_region_code": target,
        "target_host": REGIONS[target][1].removeprefix("https://"),
        "key4": hexid(rng, 4), "key4b": hexid(rng, 4), "key4c": hexid(rng, 4),
        "key_created": (d - timedelta(days=rng.randint(60, 400))).isoformat(),
        "key_purpose": rng.choice(["reconciliation-worker", "billing-service", "payout-batch", "ops-backend"]),
        "scope_missing": scope_missing, "scope_path": scope_path, "scope_action": scope_action,
        "scope_action_ko": scope_action_ko, "granted_scopes": ", ".join(granted),
        "req_count": str(req_count), "err_count": str(req_count * err_share // 100), "err_share": str(err_share),
        "ok_count": str(req_count - req_count * err_share // 100),
        "roll_date": (since - timedelta(days=1)).isoformat(), "stale_hosts": str(stale_hosts),
        "stale_host_names": ", ".join(f"worker-{i}" for i in range(1, stale_hosts)) + ", cron-1",
        "dup_pairs": str(rng.randint(2, 9)), "timeout_s": str(rng.choice([10, 20, 30])),
        "ch1": alnum(rng, 14), "ch2": alnum(rng, 14), "cus": alnum(rng, 10), "cus2": alnum(rng, 10),
        "sub": alnum(rng, 12), "sub2": alnum(rng, 12), "in1": alnum(rng, 12), "in2": alnum(rng, 12),
        "order": f"#{rng.randint(10000, 99999)}",
        "amount": money(charge, cur), "amount_disp": money_disp(charge, cur),
        "plan_a": plan_a, "plan_b": plan_b,
        "full_amt": money(full, cur), "full_disp": money_disp(full, cur),
        "prorate_amt": money(prorate, cur), "prorate_disp": money_disp(prorate, cur),
        "affected_subs": str(rng.randint(2, 14)),
        "card_brand": prof["card_brand"], "card4": prof["card4"], "card4_c": f"{rng.randint(0, 9999):04d}",
        "card_exp": f"{rng.randint(1, 12):02d}/{rng.randint(2027, 2030)}",
        "lapse_date": (d + timedelta(days=7)).isoformat(), "hold_others": str(rng.randint(3, 25)),
        "bank_name": prof["bank_name"], "bank4": prof["bank4"], "bank4b": f"{rng.randint(0, 9999):04d}",
        "bank_verified": (d - timedelta(days=rng.randint(120, 700))).isoformat(),
        "bank_change": (d - timedelta(days=rng.randint(20, 40))).isoformat(),
        "payout_id": "po_" + alnum(rng, 12), "payout_amt": money(payout, cur), "payout_disp": money_disp(payout, cur),
        "held_amt": money(payout, cur),
        "reserve_pct": str(reserve_pct), "dispute_high": f"{rng.uniform(1.1, 2.4):.2f}",
        "payout_gross": money(gross, cur), "reserve_amt": money(reserve_amt, cur), "reserve_disp": money_disp(reserve_amt, cur),
        "fees": money(fees, cur), "payout_paid": money(paid, cur), "payout_paid_disp": money_disp(paid, cur),
        "reserved_total": money(reserve_amt * rng.randint(3, 12), cur),
        "release_date": (since + timedelta(days=90)).isoformat(),
        "refund_count": str(rng.randint(40, 900)), "refund_total": money(refund_total, cur),
        "refund_date": (since - timedelta(days=1)).isoformat(), "bal_before": money(bal_before, cur),
        "neg_amt": money(neg, cur), "neg_now": money(neg * rng.randint(3, 8) // 10, cur),
        "clear_date": (d + timedelta(days=rng.randint(3, 12))).isoformat(),
        "o3": str(rng.randint(0, 255)), "o4": str(rng.randint(1, 254)),
        "conn": alnum(rng, 12), "conn_n": str(rng.randint(3, 40)),
        "next_bd": (d + timedelta(days=1)).isoformat(),
        "other_cur": "EUR" if cur == "USD" else "USD",
        "balance": money(payout * rng.randint(2, 9) // 10, cur), "pending": money(payout * rng.randint(3, 12) // 10, cur),
        "last_payout_id": "po_" + alnum(rng, 12), "last_payout": money(payout * rng.randint(5, 15) // 10, cur),
        "dispute_low": f"{rng.uniform(0.05, 0.6):.2f}",
        "n_types": str(rng.randint(4, 18)), "att_ok": str(rng.randint(200, 9000)), "latency": str(rng.randint(40, 400)),
        "transient": str(rng.randint(1, 6)),
        "req_total": f"{rng.randint(20_000, 900_000):,}", "err_small": str(e400 + e402 + e404),
        "e400": str(e400), "e402": str(e402), "e404": str(e404),
        "inv_prev2": "in_" + alnum(rng, 10), "inv_prev1": "in_" + alnum(rng, 10),
        "inv_count": str(rng.randint(20, 900)), "inv_paid": "", "inv_open": str(rng.randint(0, 12)),
        "peak": str(peak), "peak_pct": str(peak), "avg": f"{peak * rng.uniform(0.15, 0.5):.1f}", "peak_time": pk_t,
        "peak_time_end": pk_t[:3] + f"{int(pk_t[3:]) + 4:02d}", "n429": str(rng.randint(3, 40)),
        "busy_ep": rng.choice(["POST /v1/charges", "GET /v1/charges", "GET /v1/customers/{id}", "POST /v1/refunds"]),
    }
    ctx["inv_paid"] = str(int(ctx["inv_count"]) - int(ctx["inv_open"]))
    for key, tpl in C.CTX_OVERRIDES.get(cause, {}).items():
        ctx[key] = tpl.format_map(ctx)
    return ctx


def build_observations(rng: random.Random, cause: str, ctx: dict[str, str]) -> dict[str, str]:
    spec = ALL_CAUSES[cause]
    templates = {tool: rng.choice(C.NORMAL_OBS[tool]) for tool in C.TOOL_NAMES}
    templates.update(C.CLUSTER_OBS.get(spec["cluster"], {}))
    templates.update(C.SUPPORT_OBS.get(cause, {}))
    templates[spec["signature_tool"]] = spec["signature_template"]
    return {tool: templates[tool].format_map(ctx) for tool in C.TOOL_NAMES}


# --- generation -------------------------------------------------------------------------------------


def generate_tickets(rng: random.Random, customers: CustomerFactory) -> list[Ticket]:
    learn, ko_pos, inject_pos = plan_learn(rng)
    validate = plan_validate(rng)
    unknown = [c["id"] for c in C.UNKNOWN_CAUSES]
    rng.shuffle(unknown)

    # Cycle through each cause's learn templates so repeats use different wording where possible.
    used: dict[tuple[str, str], int] = {}

    def pick(cause: str, pool: str) -> tuple[str, str]:
        options = TT.TEMPLATES[cause][pool]
        k = used.get((cause, pool), 0)
        used[(cause, pool)] = k + 1
        return options[k % len(options)]

    rows: list[tuple[str, str, str, bool]] = []  # (cause, lang, segment, inject)
    for i, cause in enumerate(learn):
        rows.append((cause, "ko" if i in ko_pos else "en", "learn", i in inject_pos))
    rows += [(cause, lang, "validate", False) for cause, lang in validate]
    rows += [(cause, TT.UNKNOWN_TEMPLATES[cause][0], "unknown", False) for cause in unknown]

    tickets = []
    for seq, (cause, lang, segment, inject) in enumerate(rows, start=1):
        d = ticket_date(seq)
        prof = customers.new(lang)
        ctx = build_ctx(rng, cause, prof, d)
        if segment == "unknown":
            subject_t, body_t = TT.UNKNOWN_TEMPLATES[cause][1]
        else:
            subject_t, body_t = pick(cause, f"{segment}_{lang}")
        tickets.append(Ticket(
            id=f"T-{seq:03d}",
            seq=seq,
            lang=lang,
            segment=segment,
            customer=prof["customer"],
            subject=subject_t.format_map(ctx),
            body=body_t.format_map(ctx),
            true_root_cause=None if segment == "unknown" else cause,
            team=ALL_CAUSES[cause]["team"],
            observations=build_observations(rng, cause, ctx),
            after_drift=cause == V2,
            inject_wrong_fix=inject,
        ))
    return tickets


REFUND_EXCEPTIONS = [
    ("extended_window", "Refund window extended to 90 days under an enterprise contract."),
    ("no_restocking_fee", "Restocking fee waived for defective units."),
    ("partial_refund_cap", "Partial refunds above 30% of the order require finance approval."),
    ("goodwill_credit", "Goodwill credits allowed instead of refunds for service outages."),
    ("annual_plan_prorated", "Annual plans refundable pro rata within the first 60 days."),
]


def generate_billing_records(rng: random.Random, tickets: list[Ticket], customers: CustomerFactory) -> list[dict]:
    names: list[str] = []
    for t in tickets:
        if t.team == "billing" and t.customer not in names:
            names.append(t.customer)
    names = names[:30]
    while len(names) < 30:
        names.append(customers.new(rng.choice(["en", "en", "ko"]))["customer"])
    fees = {"Starter": 0, "Growth": 49900, "Scale": 199900}
    records = []
    for name in names:
        prof = customers.profiles[name]
        invoices = []
        for k, period in enumerate(["2026-09", "2026-10", "2026-11"]):
            invoices.append({
                "id": "in_" + alnum(rng, 10),
                "period": period,
                "amount": money(fees[prof["plan"]] + rng.randint(0, 40) * 100, "USD"),
                "currency": "USD",
                "status": "open" if k == 2 and rng.random() < 0.2 else "paid",
            })
        exceptions = []
        for policy, text in rng.sample(REFUND_EXCEPTIONS, rng.randint(0, 2)):
            approved = date(2026, rng.randint(1, 10), rng.randint(1, 28))
            exceptions.append({
                "policy": policy,
                "terms": text,
                "approved_on": approved.isoformat(),
                "expires_on": (approved + timedelta(days=365)).isoformat(),
            })
        records.append({
            "customer": name,
            "account_id": prof["acct"],
            "plan": prof["plan"],
            "settlement_currency": prof["cur"],
            "region": prof["region"],
            "payout_schedule": rng.choice(["daily", "daily", "weekly"]),
            "invoices": invoices,
            "refund_exceptions": exceptions,
        })
    return records


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def generate(seed: int, out: Path) -> dict:
    rng = random.Random(seed)
    customers = CustomerFactory(rng)
    tickets = generate_tickets(rng, customers)
    billing = generate_billing_records(rng, tickets, customers)

    out.mkdir(parents=True, exist_ok=True)
    for sub in ("docs", "docs_large"):
        shutil.rmtree(out / sub, ignore_errors=True)

    hashes: dict[str, str] = {}

    def emit(rel: str, text: str) -> None:
        _write(out / rel, text)
        hashes[rel] = hashlib.sha256(text.encode("utf-8")).hexdigest()

    causes = [*C.ROOT_CAUSES, C.POST_DRIFT_CAUSE, *C.UNKNOWN_CAUSES]
    emit("catalog.json", _json(causes))
    emit("taxonomy.md",
         "".join(f"- {c['id']}: ({c['team']}) {c['title']}\n" for c in [*C.ROOT_CAUSES, C.POST_DRIFT_CAUSE]))
    emit("tools.json", _json(C.TOOLS))
    emit("tickets.jsonl", "".join(json.dumps(asdict(t), ensure_ascii=False) + "\n" for t in tickets))
    emit("billing_records.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in billing))

    for name in CORE_DOCS:
        text = (DOCS_SRC / name).read_text(encoding="utf-8")
        emit(f"docs/{name}", text)
        emit(f"docs_large/{name}", text)
    for name, text in FILLER_DOCS:
        emit(f"docs_large/{name}", text.rstrip("\n") + "\n")

    def count(key) -> dict[str, int]:
        result: dict[str, int] = {}
        for t in tickets:
            k = key(t)
            result[k] = result.get(k, 0) + 1
        return dict(sorted(result.items()))

    manifest = {
        "seed": seed,
        "counts": {
            "tickets": len(tickets),
            "segment": count(lambda t: t.segment),
            "lang": count(lambda t: t.lang),
            "segment_lang": count(lambda t: f"{t.segment}/{t.lang}"),
            "cause": count(lambda t: t.true_root_cause or "unknown"),
            "learn_cause": {k.split("/", 1)[1]: v for k, v in
                            count(lambda t: f"{t.segment}/{t.true_root_cause}").items() if k.startswith("learn/")},
            "team": count(lambda t: t.team),
            "after_drift": sum(t.after_drift for t in tickets),
            "inject_wrong_fix": [t.id for t in tickets if t.inject_wrong_fix],
            "docs": len(CORE_DOCS),
            "docs_large": len(CORE_DOCS) + len(FILLER_DOCS),
            "billing_records": len(billing),
            "root_causes": {"known": len(C.ROOT_CAUSES), "post_drift": 1, "unknown": len(C.UNKNOWN_CAUSES)},
        },
        "files": dict(sorted(hashes.items())),
    }
    _write(out / "manifest.json", _json(manifest))
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=DATA_DIR / "generated")
    args = parser.parse_args(argv)
    manifest = generate(args.seed, args.out)
    c = manifest["counts"]
    print(f"wrote {len(manifest['files']) + 1} files to {args.out} "
          f"(tickets {c['segment']}, langs {c['lang']}, docs {c['docs']}/{c['docs_large']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
