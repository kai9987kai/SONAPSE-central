"""Command-line interface for the NEXUS research infrastructure."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from nexus_research.adapters import AdapterRegistry
from nexus_research.analysis import AnalysisEngine
from nexus_research.audit import AuditEngine
from nexus_research.checkpoints import CheckpointManager
from nexus_research.config import NexusConfig
from nexus_research.context_compiler import ContextCompiler
from nexus_research.discovery import DiscoveryEngine
from nexus_research.hf_sync import HuggingFaceManager
from nexus_research.publications import PublicationManager
from nexus_research.scheduler import CampaignScheduler
from nexus_research.schemas import RuntimeTier
from nexus_research.storage import NexusStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus", description="NEXUS Unified Research Infrastructure CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    sub.add_parser("init", help="Initialize NEXUS workspace, config, and SQLite store.")

    # provision
    p_prov = sub.add_parser("provision", help="Provision remote research infrastructure.")
    p_prov.add_argument("target", choices=["huggingface"])
    p_prov.add_argument("--dry-run", action="store_true")
    p_prov.add_argument("--public", action="store_true", help="Create public repos (requires explicit review flag).")

    # discover
    p_disc = sub.add_parser("discover", help="Run exhaustive repository discovery.")
    p_disc.add_argument("--github-owner", default=None)
    p_disc.add_argument("--hf-owner", default=None)

    # audit
    p_aud = sub.add_parser("audit", help="Audit repositories and recover historical artifacts.")
    p_aud.add_argument("--all", action="store_true")
    p_aud.add_argument("--programme", choices=["sonapse", "supermix", "shared", "all"], default="all")
    p_aud.add_argument("--max-repos", type=int, default=None)
    p_aud.add_argument("--dry-run", action="store_true")

    # archive
    p_arch = sub.add_parser("archive", help="Historical evidence archive operations.")
    arch_sub = p_arch.add_subparsers(dest="archive_cmd", required=True)
    p_imp = arch_sub.add_parser("import-history")
    p_imp.add_argument("--source", type=Path, default=None)
    arch_sub.add_parser("verify")

    # adapters
    p_adp = sub.add_parser("adapters", help="Inspect and validate experiment adapters.")
    p_adp.add_argument("action", choices=["inspect", "validate"])

    # campaign
    p_camp = sub.add_parser("campaign", help="Manage longitudinal experiment campaigns.")
    camp_sub = p_camp.add_subparsers(dest="campaign_cmd", required=True)
    p_cc = camp_sub.add_parser("create")
    p_cc.add_argument("--programme", choices=["sonapse", "supermix", "all"], default="all")
    p_cc.add_argument("--tier", choices=[t.value for t in RuntimeTier], default=RuntimeTier.SMOKE.value)
    p_cc.add_argument("--seeds", nargs="+", type=int, default=[42, 137])
    p_cc.add_argument("--include-discovered", action="store_true")
    p_cc.add_argument("--max-discovered", type=int, default=30)
    p_cs = camp_sub.add_parser("start")
    p_cs.add_argument("--max-experiments", type=int, default=None)
    camp_sub.add_parser("pause")
    camp_sub.add_parser("resume")
    camp_sub.add_parser("stop")

    # experiment
    p_exp = sub.add_parser("experiment", help="Inspect experiments.")
    p_exp.add_argument("action", choices=["status", "list"])
    p_exp.add_argument("--programme", default="all")

    # checkpoint
    p_ckpt = sub.add_parser("checkpoint", help="Manage and verify checkpoints.")
    p_ckpt.add_argument("action", choices=["list", "verify", "acquire"])
    p_ckpt.add_argument("--programme", default="all")
    p_ckpt.add_argument("--id", default=None)

    # storage
    p_stor = sub.add_parser("storage", help="Inspect tiered storage and safely recover space.")
    p_stor.add_argument("action", choices=["inspect", "recover"])
    p_stor.add_argument("--dry-run", action="store_true")

    # sync
    p_sync = sub.add_parser("sync", help="Synchronise evidence to Hugging Face.")
    p_sync.add_argument("--huggingface", action="store_true", required=True)
    p_sync.add_argument("--dry-run", action="store_true")

    # analyse
    p_ana = sub.add_parser("analyse", help="Run statistical and cross-programme analysis.")
    p_ana.add_argument("--programme", choices=["sonapse", "supermix", "all"], default="all")
    p_ana.add_argument("--cross-research", action="store_true")

    # research
    p_res = sub.add_parser("research", help="Generate hypotheses and scientific reports.")
    p_res.add_argument("action", choices=["hypotheses", "report", "coverage"])
    p_res.add_argument("--programme", default="all")
    p_res.add_argument("--synced", action="store_true")

    # context
    p_ctx = sub.add_parser("context", help="Compile portable AI research context packages.")
    ctx_sub = p_ctx.add_subparsers(dest="context_cmd", required=True)
    p_ce = ctx_sub.add_parser("export")
    p_ce.add_argument("--programme", default="all")
    p_ce.add_argument("--topic", default=None)
    p_ce.add_argument("--include-negative-results", action="store_true", default=True)
    p_ce.add_argument("--for-project", default=None)
    p_ce.add_argument("--format", choices=["markdown", "json", "jsonl", "zip"], default="markdown")
    p_ce.add_argument("--max-tokens", type=int, default=8000)

    # dashboard
    p_dash = sub.add_parser("dashboard", help="Launch local Research Observatory web dashboard.")
    p_dash.add_argument("--host", default="127.0.0.1")
    p_dash.add_argument("--port", type=int, default=8765)

    # worker
    p_wrk = sub.add_parser("worker", help="Manage persistent autonomous background research worker.")
    p_wrk.add_argument("action", choices=["run", "status", "stop"], default="run", nargs="?")
    p_wrk.add_argument("--poll-seconds", type=int, default=15)
    p_wrk.add_argument("--max-iterations", type=int, default=None)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = NexusConfig.load()
    cfg.ensure_dirs()
    store = NexusStore(cfg)

    if args.command == "init":
        cfg_path = cfg.save()
        print(json.dumps({"initialized": True, "config": str(cfg_path), "db": str(cfg.db_path)}, indent=2))
        return 0

    if args.command == "provision":
        mgr = HuggingFaceManager(cfg)
        res = mgr.provision_repositories(dry_run=args.dry_run, private=not args.public)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "discover":
        eng = DiscoveryEngine(cfg, store)
        out: dict = {}
        if args.github_owner or not args.hf_owner:
            gh_recs = eng.discover_github(owner=args.github_owner)
            out["github_discovered"] = len(gh_recs)
        if args.hf_owner or not args.github_owner:
            hf_recs = eng.discover_huggingface(owner=args.hf_owner)
            out["huggingface_discovered"] = len(hf_recs)
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "audit":
        prog = "all" if args.all else args.programme
        if args.dry_run:
            projs = store.list_projects(programme=prog)[: args.max_repos]
            print(json.dumps({"dry_run": True, "would_audit": [p.project_id for p in projs]}, indent=2))
            return 0
        aud = AuditEngine(cfg, store)
        res = aud.audit_programme(programme=prog, max_repos=args.max_repos)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "archive":
        aud = AuditEngine(cfg, store)
        if args.archive_cmd == "import-history":
            src = args.source or cfg.root_dir
            imported = aud.import_history_from_dir(src)
            print(json.dumps({"imported_count": len(imported), "ids": [e.experiment_id for e in imported]}, indent=2))
            return 0
        if args.archive_cmd == "verify":
            print(json.dumps(aud.verify_archive(), indent=2))
            return 0

    if args.command == "adapters":
        reg = AdapterRegistry()
        if args.action == "inspect":
            print(json.dumps([s.model_dump(mode="json") for s in reg.list_specs()], indent=2))
        else:
            print(json.dumps(reg.validate_all(), indent=2))
        return 0

    if args.command == "campaign":
        sched = CampaignScheduler(cfg, store)
        if args.campaign_cmd == "create":
            camp = sched.create_campaign(
                programme=args.programme,
                tier=RuntimeTier(args.tier),
                seeds=args.seeds,
                include_discovered_repos=args.include_discovered,
                max_discovered_repos=args.max_discovered,
            )
            print(json.dumps(camp, indent=2))
        elif args.campaign_cmd == "start":
            done = sched.start(max_experiments=args.max_experiments)
            print(json.dumps({"executed": len(done), "results": [{e.experiment_id: e.status.value} for e in done]}, indent=2))
        elif args.campaign_cmd == "pause":
            flag = sched.pause()
            print(json.dumps({"paused": True, "flag": str(flag)}, indent=2))
        elif args.campaign_cmd == "resume":
            done = sched.resume()
            print(json.dumps({"resumed_executed": len(done)}, indent=2))
        elif args.campaign_cmd == "stop":
            stopped = sched.stop()
            print(json.dumps({"stopped_queued": stopped}, indent=2))
        return 0

    if args.command == "experiment":
        exps = store.list_experiments(programme=args.programme)
        if args.action == "status":
            counts: dict = {}
            for e in exps:
                counts[e.status.value] = counts.get(e.status.value, 0) + 1
            print(json.dumps({"total": len(exps), "by_status": counts}, indent=2))
        else:
            print(json.dumps([{"experiment_id": e.experiment_id, "programme": e.programme.value, "status": e.status.value, "metrics": e.evaluation_metrics} for e in exps], indent=2))
        return 0

    if args.command == "checkpoint":
        cm = CheckpointManager(cfg, store)
        if args.action == "list":
            print(json.dumps([c.model_dump(mode="json") for c in store.list_checkpoints(programme=args.programme)], indent=2))
        elif args.action == "acquire":
            if not args.id:
                raise SystemExit("--id is required for checkpoint acquire")
            p = cm.acquire_checkpoint(args.id)
            print(json.dumps({"acquired": args.id, "path": str(p)}, indent=2))
        else:
            print(json.dumps(cm.verify_all(), indent=2))
        return 0

    if args.command == "storage":
        from nexus_research.storage_tiers import StorageManager

        sm = StorageManager(cfg, store)
        if args.action == "inspect":
            print(json.dumps(sm.inspect_storage(), indent=2))
        else:
            print(json.dumps(sm.recover_storage(dry_run=args.dry_run), indent=2))
        return 0

    if args.command == "sync":
        mgr = HuggingFaceManager(cfg)
        print(json.dumps(mgr.sync_evidence(dry_run=args.dry_run), indent=2))
        return 0

    if args.command == "analyse":
        eng = AnalysisEngine(cfg, store)
        if args.cross_research:
            print(json.dumps(eng.synthesize_cross_research(), indent=2))
        else:
            print(json.dumps(eng.analyse_programme(args.programme), indent=2))
        return 0

    if args.command == "research":
        if args.action == "hypotheses":
            hyps = AnalysisEngine(cfg, store).generate_hypotheses()
            print(json.dumps([h.model_dump(mode="json") for h in hyps], indent=2))
        elif args.action == "coverage":
            paths = PublicationManager(cfg, store).generate_full_coverage_report(hf_synced=args.synced)
            print(json.dumps({k: str(v) for k, v in paths.items()}, indent=2))
        else:
            paths = PublicationManager(cfg, store).generate_report(programme=args.programme)
            print(json.dumps({k: str(v) for k, v in paths.items()}, indent=2))
        return 0

    if args.command == "context":
        out = ContextCompiler(cfg, store).export_context(
            programme=args.programme,
            topic=args.topic,
            include_negative_results=args.include_negative_results,
            for_project=args.for_project,
            fmt=args.format,
            max_tokens=args.max_tokens,
        )
        print(json.dumps({"exported_context": str(out)}, indent=2))
        return 0

    if args.command == "dashboard":
        import uvicorn
        from nexus_research.dashboard import create_app

        uvicorn.run(create_app(cfg), host=args.host, port=args.port)
        return 0

    if args.command == "worker":
        from nexus_research.worker import PersistentResearchWorker

        wrk = PersistentResearchWorker(cfg)
        if args.action == "status":
            print(json.dumps(wrk.status(), indent=2))
        elif args.action == "stop":
            flag = wrk.request_stop()
            print(json.dumps({"stop_requested": True, "flag": str(flag)}, indent=2))
        else:
            wrk.run_forever(poll_seconds=args.poll_seconds, max_iterations=args.max_iterations)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
