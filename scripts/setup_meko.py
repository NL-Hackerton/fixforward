"""Provision FixForward's Meko context: three datapacks, the knowledge base, and (Cloud) an AMP Postgres.

Usage: python scripts/setup_meko.py [--amp] [--skip-docs]
State (datapack ids, database URL) is written to .fixforward/state.json (git-ignored).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import secrets
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fixforward.config import ROOT, load_settings  # noqa: E402
from fixforward.kb import upload_document  # noqa: E402
from fixforward.meko import McpTransport, MekoClient, MekoError  # noqa: E402

DATA = ROOT / "data" / "generated"
ROLES = {
    "shared": "FixForward shared support context: product docs, approved fixes, ticket conversations and decision traces.",
    "staging": "FixForward quarantine: fix candidates waiting for human review. Not searched by support agents.",
    "billing": "FixForward billing-only records (synthetic). Readable by the billing specialist and the curator only.",
}


STATE_PATH = None  # set in main_async from the active backend


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=1))
    STATE_PATH.chmod(0o600)


async def ensure_datapacks(meko: MekoClient, conv: str, prefix: str, state: dict) -> dict:
    ids = state.setdefault("datapacks", {})
    for role, description in ROLES.items():
        name = f"{prefix}-{role}"
        if role not in ids:
            found = await meko.call("datapack_search", agent_id="setup", conversation_id=conv, name=name)
            rows = (found or {}).get("datapacks") or []
            if rows:
                ids[role] = rows[0]["datapack_id"]
            else:
                created = await meko.call("datapack_create", agent_id="setup", conversation_id=conv, name=name)
                ids[role] = created["datapack_id"]
                print(f"created datapack {name} ({ids[role]})")
        await meko.call("datapack_update", agent_id="setup", conversation_id=conv, datapack_id=ids[role],
                        description=description)
    save_state(state)
    return ids


async def ensure_amp(meko: MekoClient, conv: str, shared_id: str, state: dict) -> None:
    if state.get("database_url"):
        return
    clusters = await meko.call("amp_cluster_list", agent_id="setup", conversation_id=conv, datapack_id=shared_id)
    if clusters:
        raise SystemExit("An AMP cluster already exists in the shared datapack but its password is not in "
                         ".fixforward/state.json. Put DATABASE_URL in .env, or delete the cluster and rerun.")
    password = secrets.token_urlsafe(24)
    ip = urllib.request.urlopen("https://api.ipify.org", timeout=20).read().decode().strip()
    print("creating AMP Postgres in the shared datapack (can take a few minutes)…")
    cluster = await meko.call("amp_cluster_create", agent_id="setup", conversation_id=conv, datapack_id=shared_id,
                              name="fixforward-ops", with_writer=True, password=password,
                              connectivity_mode="ingress_external", allowed_cidrs=[f"{ip}/32"])
    branch = cluster["default_branch"]["branch_id"]
    for _ in range(60):
        computes = await meko.call("amp_compute_list", agent_id="setup", conversation_id=conv, datapack_id=shared_id,
                                   cluster_id=cluster["id"], branch_id=branch)
        if computes and computes[0].get("address"):
            break
        await asyncio.sleep(5)
    else:
        raise SystemExit("AMP endpoint did not report an address in time")
    host, port = computes[0]["address"].rsplit(":", 1)
    user = computes[0].get("login_user") or "cloud_admin"
    state["amp"] = {"cluster_id": cluster["id"], "branch_id": branch, "compute_id": computes[0]["id"],
                    "host": host, "port": int(port), "user": user, "allowed_cidr": f"{ip}/32"}
    state["database_url"] = f"postgresql://{user}:{password}@{host}:{port}/postgres?sslmode=require"
    save_state(state)
    print(f"AMP ready at {host}:{port} (allow-listed {ip}/32)")


def records_markdown(records: list[dict]) -> bytes:
    """One section per customer so a search for the customer name returns its billing record."""
    parts = ["# Ledgerline billing records (synthetic)\n"]
    for rec in records:
        name = rec.get("customer") or rec.get("name") or "customer"
        body = "\n".join(f"- {k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}"
                         for k, v in rec.items())
        parts.append(f"## {name}\n{body}\n")
    return "\n".join(parts).encode()


async def upload_docs(meko: MekoClient, conv: str, state: dict, docs: str = "docs") -> None:
    done = state.setdefault("uploaded", {})
    targets = [("shared", p) for p in sorted((DATA / docs).glob("*.md"))]
    billing = DATA / "billing_records.jsonl"
    if billing.exists():
        targets.append(("billing", billing))
    for role, path in targets:
        data = path.read_bytes()
        key = f"{role}:{path.name}"
        if done.get(key) == "completed":
            continue
        filename = path.name
        if path.suffix == ".jsonl":
            filename = path.stem + ".md"
            data = records_markdown([json.loads(line) for line in data.decode().splitlines() if line.strip()])
        status = await upload_document(meko, agent_id="setup", conversation_id=conv, filename=filename,
                                       data=data, datapack=role, path=path if path.suffix == ".md" else None)
        done[key] = status.get("state")
        save_state(state)
        print(f"{key}: {status.get('state')}")


async def main_async(args) -> None:
    global STATE_PATH
    settings = load_settings()
    STATE_PATH = settings.state_file
    state = json.loads(STATE_PATH.read_text()) if STATE_PATH.exists() else {}
    async with McpTransport(settings.meko_url, settings.meko_api_key) as transport:
        meko = MekoClient(transport, backend=settings.meko_backend)
        conv = await meko.new_conversation("setup", "FixForward setup")
        ids = await ensure_datapacks(meko, conv, settings.datapack_name, state)
        from fixforward.policy import Datapacks
        meko.datapacks = Datapacks(ids["shared"], ids["staging"], ids["billing"])
        if args.amp:
            if not settings.is_cloud:
                raise SystemExit("--amp needs MEKO_BACKEND=cloud; use DATABASE_URL with a local Postgres instead")
            await ensure_amp(meko, conv, ids["shared"], state)
        if not args.skip_docs:
            try:
                await upload_docs(meko, conv, state, args.docs)
            except MekoError as exc:
                raise SystemExit(f"knowledge upload failed: {exc}")
    print(f"state written to {STATE_PATH.relative_to(ROOT)}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--amp", action="store_true", help="create an AMP Postgres in the shared datapack (Meko Cloud)")
    p.add_argument("--skip-docs", action="store_true")
    p.add_argument("--docs", default="docs", choices=["docs", "docs_large"],
                   help="docs_large adds 48 more documents (used for the 60-document scaling run)")
    asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__":
    main()
