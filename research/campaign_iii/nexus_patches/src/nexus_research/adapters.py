"""Universal repository execution adapters for SONAPSE and SUPERMIX."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np
from pydantic import BaseModel, Field

from nexus_research.schemas import (
    Programme,
    RuntimeTier,
    SonapseTelemetry,
    SupermixTelemetry,
)

StepCallback = Callable[[int, Dict[str, float], Optional[Path]], None]


class AdapterSpec(BaseModel):
    adapter_name: str
    adapter_version: str = "0.2.0"
    programme: Programme
    supported_protocols: List[str] = Field(default_factory=lambda: ["smoke", "pilot", "extended"])
    entry_points: List[str] = Field(default_factory=list)
    config_schema: Dict[str, Any] = Field(default_factory=dict)
    metric_mappings: Dict[str, str] = Field(default_factory=dict)
    supports_checkpoint: bool = False
    supports_resume: bool = False
    estimated_ram_mb: int = 256
    runtime_tier_steps: Dict[str, int] = Field(
        default_factory=lambda: {
            "smoke": 25,
            "pilot": 100,
            "extended": 400,
            "longitudinal": 1200,
            "deep_longitudinal": 3000,
            "multi_generation": 5000,
        }
    )


class AdapterRunResult(BaseModel):
    success: bool
    steps_completed: int
    duration_seconds: float = 0.0
    git_revision: Optional[str] = None
    metrics: Dict[str, float] = Field(default_factory=dict)
    metric_definitions: Dict[str, str] = Field(default_factory=dict)
    sonapse_telemetry: Optional[SonapseTelemetry] = None
    supermix_telemetry: Optional[SupermixTelemetry] = None
    checkpoint_path: Optional[str] = None
    checkpoint_format: Optional[str] = None
    failure_reason: Optional[str] = None
    stdout_tail: str = ""


class BaseAdapter(ABC):
    spec: AdapterSpec

    def inspect(self, repo_dir: Optional[Path] = None) -> Dict[str, Any]:
        return {
            "adapter": self.spec.adapter_name,
            "version": self.spec.adapter_version,
            "programme": self.spec.programme.value,
            "supports_checkpoint": self.spec.supports_checkpoint,
            "supports_resume": self.spec.supports_resume,
            "repo_present": bool(repo_dir and repo_dir.exists()),
        }

    def validate(self, repo_dir: Optional[Path] = None) -> tuple[bool, str]:
        return True, "Valid"

    @abstractmethod
    def run(
        self,
        config: Dict[str, Any],
        work_dir: Path,
        tier: RuntimeTier = RuntimeTier.SMOKE,
        resume_checkpoint: Optional[Path] = None,
        step_callback: Optional[StepCallback] = None,
    ) -> AdapterRunResult:
        ...


class OriginalRepoPythonAdapter(BaseAdapter):
    """Executes genuine existing repository experiments in a disposable shallow clone."""

    spec = AdapterSpec(
        adapter_name="original_repo_python",
        adapter_version="0.2.0",
        programme=Programme.SHARED,
        supported_protocols=["smoke", "pilot", "extended"],
        entry_points=["<repository_entrypoint>"],
        supports_checkpoint=True,
        supports_resume=True,
        estimated_ram_mb=512,
    )

    @staticmethod
    def _parse_metrics_from_stdout(stdout: str) -> Dict[str, float]:
        metrics: Dict[str, float] = {}
        for line in stdout.splitlines()[-80:]:
            line_s = line.strip()
            if line_s.startswith("{") and line_s.endswith("}"):
                try:
                    obj = json.loads(line_s)
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            if isinstance(v, (int, float)) and not isinstance(v, bool):
                                metrics[str(k)] = float(v)
                except Exception:
                    pass
            for m in re.finditer(r"\b(loss|val_loss|train_loss|accuracy|acc|reward|fitness|score|error|mse|mae|f1)\s*[:=]\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", line_s, re.I):
                metrics[m.group(1).lower()] = float(m.group(2))
        return metrics

    def run(
        self,
        config: Dict[str, Any],
        work_dir: Path,
        tier: RuntimeTier = RuntimeTier.SMOKE,
        resume_checkpoint: Optional[Path] = None,
        step_callback: Optional[StepCallback] = None,
    ) -> AdapterRunResult:
        repo_url = str(config["repository_url"])
        entrypoint = str(config["entrypoint"])
        seed = int(config.get("seed", 42))
        t0 = time.perf_counter()

        clone_dir = work_dir / "repo"
        from nexus_research.acquisition import RepoAcquisitionManager
        from nexus_research.config import NexusConfig

        acq = RepoAcquisitionManager(NexusConfig.load())
        git_sha, acq_msg = acq.acquire_selective(repo_url, clone_dir)
        if not git_sha:
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                duration_seconds=round(time.perf_counter() - t0, 3),
                failure_reason=f"Selective acquisition failed: {acq_msg}",
            )

        script = clone_dir / entrypoint
        if not script.exists():
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                git_revision=git_sha,
                duration_seconds=round(time.perf_counter() - t0, 3),
                failure_reason=f"Entrypoint `{entrypoint}` not found.",
            )

        # Use `python -m <module>` when entrypoint is inside a Python package
        rel_ep = Path(entrypoint)
        if (script.parent / "__init__.py").exists():
            mod_parts = list(rel_ep.parts)
            if mod_parts and mod_parts[0] == "src":
                mod_parts = mod_parts[1:]
            mod_name = ".".join(mod_parts).removesuffix(".py")
            base_exec = [sys.executable, "-m", mod_name]
        else:
            base_exec = [sys.executable, str(script)]

        cmd = list(base_exec)
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["NEXUS_SEED"] = str(seed)
        py_paths = [str(clone_dir)]
        if (clone_dir / "src").exists():
            py_paths.insert(0, str(clone_dir / "src"))
        env["PYTHONPATH"] = os.pathsep.join(py_paths)

        explicit_args = config.get("cli_args")
        if config.get("skip_help_probe"):
            help_txt = ""
            if isinstance(explicit_args, list) and explicit_args:
                cmd.extend([str(a) for a in explicit_args])
        else:
            help_res = subprocess.run(
                [*base_exec, "--help"],
                cwd=str(clone_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            help_txt = (help_res.stdout + help_res.stderr).lower() if help_res.returncode == 0 else ""
            if isinstance(explicit_args, list) and explicit_args:
                cmd.extend([str(a) for a in explicit_args])
            else:
                for subcmd in ("run-experiments", "experiments", "benchmark", "pilot", "smoke", "eval", "train", "run"):
                    if re.search(rf"[\{{,\s]{re.escape(subcmd)}[\}},\s]", help_txt):
                        if subcmd == "smoke" and tier == RuntimeTier.PILOT and "pilot" in help_txt:
                            cmd.append("pilot")
                        else:
                            cmd.append(subcmd)
                        break
        if "--seed" in help_txt:
            cmd.extend(["--seed", str(seed)])
        if "--steps" in help_txt:
            cmd.extend(["--steps", "20" if tier == RuntimeTier.SMOKE else "80"])
        elif "--epochs" in help_txt:
            cmd.extend(["--epochs", "2" if tier == RuntimeTier.SMOKE else "5"])
        if resume_checkpoint and resume_checkpoint.exists() and "--resume" in help_txt:
            cmd.extend(["--resume", str(resume_checkpoint)])

        timeout_sec = int(config.get("timeout_sec", 120 if tier == RuntimeTier.SMOKE else (420 if tier == RuntimeTier.PILOT else 900)))
        before_files = set(clone_dir.rglob("*"))

        # Apply optional YAML/JSON config overrides in the disposable clone (e.g. true seed propagation)
        cfg_overrides = config.get("config_overrides")
        if isinstance(cfg_overrides, dict):
            import yaml

            for rel_cfg, patch_dict in cfg_overrides.items():
                cfg_file = clone_dir / str(rel_cfg)
                if cfg_file.exists() and isinstance(patch_dict, dict):
                    if cfg_file.suffix.lower() in (".yaml", ".yml"):
                        loaded = yaml.safe_load(cfg_file.read_text(encoding="utf-8")) or {}
                        for pk, pv in patch_dict.items():
                            if isinstance(pv, dict) and isinstance(loaded.get(pk), dict):
                                loaded[pk].update(pv)
                            else:
                                loaded[pk] = pv
                        cfg_file.write_text(yaml.safe_dump(loaded, sort_keys=False), encoding="utf-8")
                    elif cfg_file.suffix.lower() == ".json":
                        loaded = json.loads(cfg_file.read_text(encoding="utf-8"))
                        if isinstance(loaded, dict):
                            loaded.update(patch_dict)
                            cfg_file.write_text(json.dumps(loaded, indent=2), encoding="utf-8")

        # Optional repository-specific setup / pre-commands (e.g. synthetic data gen or continuation step)
        for pre_cmd in config.get("pre_commands", []):
            if isinstance(pre_cmd, list) and pre_cmd:
                resolved_pre = [sys.executable if tok == "python" else str(tok) for tok in pre_cmd]
                subprocess.run(
                    resolved_pre,
                    cwd=str(clone_dir),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=min(120, timeout_sec),
                    check=False,
                )

        try:
            res = subprocess.run(
                cmd,
                cwd=str(clone_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
            timed_out = False
            stdout = res.stdout
            stderr = res.stderr
            rc = res.returncode
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            stdout = (exc.stdout or b"").decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = (exc.stderr or b"").decode("utf-8", errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            rc = -1

        duration = round(time.perf_counter() - t0, 3)
        metrics = self._parse_metrics_from_stdout(stdout)

        # Check newly emitted JSON, CSV, or checkpoint files
        after_files = set(clone_dir.rglob("*"))
        new_files = [p for p in (after_files - before_files) if p.is_file() and ".git" not in p.parts]
        ckpt_path: Optional[str] = None
        ckpt_fmt: Optional[str] = None

        def _flat(obj: Any, pfx: str = "") -> Dict[str, float]:
            out: Dict[str, float] = {}
            if isinstance(obj, dict):
                for k, v in obj.items():
                    key = f"{pfx}.{k}" if pfx else str(k)
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        out[key] = float(v)
                    elif isinstance(v, (dict, list)) and len(out) < 35:
                        out.update(_flat(v, key))
            elif isinstance(obj, list) and obj and isinstance(obj[-1], dict):
                out.update(_flat(obj[-1], pfx))
            return out

        for nf in new_files:
            ext = nf.suffix.lower()
            if ext in (".json", ".genrun") and nf.stat().st_size < 5_000_000:
                try:
                    data = json.loads(nf.read_text(encoding="utf-8"))
                    metrics.update(_flat(data))
                    if ext == ".genrun":
                        ckpt_path = str(nf)
                        ckpt_fmt = "json"
                except Exception:
                    pass
            elif ext in (".pt", ".pth", ".safetensors", ".npz", ".scx") and nf.stat().st_size < 25_000_000:
                ckpt_path = str(nf)
                ckpt_fmt = "torch_weights_only" if ext in (".pt", ".pth") else ext.lstrip(".")

        if timed_out:
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                duration_seconds=duration,
                git_revision=git_sha,
                metrics=metrics,
                checkpoint_path=ckpt_path,
                checkpoint_format=ckpt_fmt,
                failure_reason=f"Execution timed out after {timeout_sec}s (non-terminating loop or GUI/server entrypoint).",
                stdout_tail=stdout[-400:],
            )

        if rc != 0:
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                duration_seconds=duration,
                git_revision=git_sha,
                metrics=metrics,
                checkpoint_path=ckpt_path,
                checkpoint_format=ckpt_fmt,
                failure_reason=f"Exit code {rc}: {stderr.strip()[-300:]}",
                stdout_tail=stdout[-400:],
            )

        # Native step accounting: only a counter the entrypoint actually emitted is recorded.
        # A successful process with no counter records 0 steps and an explicit flag (it used to record 1).
        native = metrics.get("steps", metrics.get("epochs"))
        definitions = {k: f"Emitted by {entrypoint}" for k in metrics}
        if native is None:
            metrics["native_counter_absent"] = 1.0
            definitions["native_counter_absent"] = "Entrypoint emitted no steps/epochs counter; training_steps recorded as 0, not inferred"
        return AdapterRunResult(
            success=True,
            steps_completed=int(native) if native is not None else 0,
            duration_seconds=duration,
            git_revision=git_sha,
            metrics=metrics,
            metric_definitions=definitions,
            checkpoint_path=ckpt_path,
            checkpoint_format=ckpt_fmt,
            stdout_tail=stdout[-400:],
        )


class SonapseConnectomeAdapter(BaseAdapter):
    """NEXUS reference baseline: CPU-first structural plasticity & dual-soma connectome."""

    spec = AdapterSpec(
        adapter_name="sonapse_connectome_plasticity",
        adapter_version="0.2.0",
        programme=Programme.SONAPSE,
        supported_protocols=["smoke", "pilot", "extended", "longitudinal"],
        entry_points=["sonapse_central.experiments.connectome_plasticity"],
        config_schema={
            "n_neurons": {"type": "int", "default": 48},
            "plasticity_rate": {"type": "float", "default": 0.02},
            "homeostatic_target": {"type": "float", "default": 0.25},
            "prune_threshold": {"type": "float", "default": 0.015},
            "enable_dual_soma": {"type": "bool", "default": True},
            "seed": {"type": "int", "default": 42},
        },
        metric_mappings={
            "memory_retention_score": "Higher is better [0,1]; cosine retention of associative recall.",
            "prediction_error": "Lower is better; MSE on temporal pattern prediction.",
            "connectome_stability": "Higher is better [0,1]; 1 - normalised weight drift.",
        },
        supports_checkpoint=True,
        supports_resume=True,
        estimated_ram_mb=128,
    )

    def run(
        self,
        config: Dict[str, Any],
        work_dir: Path,
        tier: RuntimeTier = RuntimeTier.SMOKE,
        resume_checkpoint: Optional[Path] = None,
        step_callback: Optional[StepCallback] = None,
    ) -> AdapterRunResult:
        work_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        seed = int(config.get("seed", 42))
        n_neurons = int(config.get("n_neurons", 48))
        lr = float(config.get("plasticity_rate", 0.02))
        target_rate = float(config.get("homeostatic_target", 0.25))
        prune_thr = float(config.get("prune_threshold", 0.015))
        dual_soma = bool(config.get("enable_dual_soma", True))
        total_steps = int(config.get("steps", self.spec.runtime_tier_steps.get(tier.value, 40)))

        rng = np.random.default_rng(seed)
        start_step = 0
        if resume_checkpoint and resume_checkpoint.exists():
            data = np.load(resume_checkpoint, allow_pickle=False)
            weights = data["weights"]
            dendrite_state = data["dendrite_state"]
            start_step = int(data["step"][0])
        else:
            weights = rng.normal(0.0, 0.18, size=(n_neurons, n_neurons)).astype(np.float32)
            np.fill_diagonal(weights, 0.0)
            inhib_idx = int(0.8 * n_neurons)
            weights[:, inhib_idx:] = -np.abs(weights[:, inhib_idx:])
            weights[:, :inhib_idx] = np.abs(weights[:, :inhib_idx])
            dendrite_state = np.zeros(n_neurons, dtype=np.float32)

        pattern_a = (rng.random(n_neurons) > 0.65).astype(np.float32)
        pattern_b = np.roll(pattern_a, 3)

        plasticity_events = 0
        pruned_total = 0
        neurogenesis_events = 0
        last_error = 1.0
        retention = 0.0
        stability = 1.0
        ckpt_file = work_dir / "connectome_latest.npz"

        for step in range(start_step + 1, start_step + total_steps + 1):
            x = pattern_a if step % 2 == 1 else pattern_b
            target = pattern_b if step % 2 == 1 else pattern_a
            soma_drive = weights @ x
            if dual_soma:
                dendrite_state = 0.7 * dendrite_state + 0.3 * np.tanh(soma_drive)
                act = 1.0 / (1.0 + np.exp(-np.clip(soma_drive + 0.35 * dendrite_state, -10.0, 10.0)))
            else:
                act = 1.0 / (1.0 + np.exp(-np.clip(soma_drive, -10.0, 10.0)))

            err = target - act
            last_error = float(np.mean(err**2))
            if not np.isfinite(last_error):
                return AdapterRunResult(
                    success=False,
                    steps_completed=step - start_step,
                    duration_seconds=round(time.perf_counter() - t0, 3),
                    failure_reason="Numerical divergence (NaN/Inf in prediction error).",
                )

            dw = lr * (np.outer(err, x) - 0.01 * weights)
            np.fill_diagonal(dw, 0.0)
            prev_w = weights.copy()
            weights = np.clip(weights + dw, -1.5, 1.5)
            plasticity_events += int(np.sum(np.abs(dw) > 1e-4))
            mean_act = float(np.mean(act))
            weights *= float(np.clip(1.0 + 0.02 * (target_rate - mean_act), 0.95, 1.05))

            if step % 10 == 0:
                small = (np.abs(weights) < prune_thr) & (weights != 0.0)
                pruned_now = int(np.sum(small))
                weights[small] = 0.0
                pruned_total += pruned_now
                if pruned_now > 0:
                    zero_mask = weights == 0.0
                    np.fill_diagonal(zero_mask, False)
                    candidates = np.argwhere(zero_mask)
                    if len(candidates) > 0:
                        regrow_n = min(len(candidates), max(1, pruned_now // 4))
                        chosen = candidates[rng.choice(len(candidates), size=regrow_n, replace=False)]
                        for r_i, c_i in chosen:
                            weights[r_i, c_i] = float(rng.normal(0.0, 0.05))
                        neurogenesis_events += regrow_n

            recall = 1.0 / (1.0 + np.exp(-np.clip(weights @ pattern_a, -10.0, 10.0)))
            denom = float(np.linalg.norm(recall) * np.linalg.norm(pattern_b)) + 1e-8
            retention = float(np.dot(recall, pattern_b) / denom)
            drift = float(np.linalg.norm(weights - prev_w) / (np.linalg.norm(prev_w) + 1e-8))
            stability = float(max(0.0, 1.0 - drift))

            if step % max(1, total_steps // 10) == 0 or step == start_step + total_steps:
                np.savez(ckpt_file, weights=weights, dendrite_state=dendrite_state, step=np.array([step], dtype=np.int64))
                if step_callback:
                    step_callback(
                        step,
                        {"prediction_error": last_error, "memory_retention_score": retention, "connectome_stability": stability},
                        ckpt_file,
                    )

        syn_count = int(np.sum(weights != 0.0))
        density = float(syn_count / max(1, n_neurons * (n_neurons - 1)))
        ei_ratio = float(np.sum(weights > 0) / max(1, np.sum(weights < 0)))
        telemetry = SonapseTelemetry(
            neuron_count=n_neurons,
            active_neuron_count=int(np.sum(np.abs(weights).sum(axis=1) > 0.05)),
            synapse_count=syn_count,
            connection_density=density,
            ei_balance=ei_ratio,
            mean_firing_rate=float(np.mean(act)),
            plasticity_events=plasticity_events,
            pruned_synapses=pruned_total,
            neurogenesis_events=neurogenesis_events,
            graft_count=1 if dual_soma else 0,
            homeostatic_stability=stability,
            memory_retention_score=retention,
            prediction_error=last_error,
            connectome_stability=stability,
        )
        return AdapterRunResult(
            success=True,
            steps_completed=total_steps,
            duration_seconds=round(time.perf_counter() - t0, 3),
            metrics={
                "prediction_error": round(last_error, 6),
                "memory_retention_score": round(retention, 6),
                "connectome_stability": round(stability, 6),
                "connection_density": round(density, 6),
            },
            metric_definitions=self.spec.metric_mappings,
            sonapse_telemetry=telemetry,
            checkpoint_path=str(ckpt_file),
            checkpoint_format="npz",
        )


class SupermixMoEAdapter(BaseAdapter):
    """NEXUS reference baseline: CPU-first PyTorch Mixture-of-Experts experiment."""

    spec = AdapterSpec(
        adapter_name="supermix_moe_continual",
        adapter_version="0.2.0",
        programme=Programme.SUPERMIX,
        supported_protocols=["smoke", "pilot", "extended", "longitudinal"],
        entry_points=["supermix_central.experiments.moe_continual"],
        config_schema={
            "input_dim": {"type": "int", "default": 16},
            "hidden_dim": {"type": "int", "default": 32},
            "num_experts": {"type": "int", "default": 4},
            "lr": {"type": "float", "default": 0.01},
            "seed": {"type": "int", "default": 42},
        },
        metric_mappings={
            "val_loss": "Lower is better; cross-entropy loss on held-out validation split.",
            "test_accuracy": "Higher is better [0,1]; classification accuracy on held-out split.",
            "expert_utilisation_entropy": "Higher is better; normalised entropy of router probabilities.",
        },
        supports_checkpoint=True,
        supports_resume=True,
        estimated_ram_mb=256,
    )

    def run(
        self,
        config: Dict[str, Any],
        work_dir: Path,
        tier: RuntimeTier = RuntimeTier.SMOKE,
        resume_checkpoint: Optional[Path] = None,
        step_callback: Optional[StepCallback] = None,
    ) -> AdapterRunResult:
        import torch
        import torch.nn as nn

        work_dir.mkdir(parents=True, exist_ok=True)
        seed = int(config.get("seed", 42))
        in_dim = int(config.get("input_dim", 16))
        hid_dim = int(config.get("hidden_dim", 32))
        n_exp = int(config.get("num_experts", 4))
        lr = float(config.get("lr", 0.01))
        total_steps = int(config.get("steps", self.spec.runtime_tier_steps.get(tier.value, 40)))
        torch.manual_seed(seed)

        class TinyMoE(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                self.router = nn.Linear(in_dim, n_exp)
                self.experts = nn.ModuleList(
                    [nn.Sequential(nn.Linear(in_dim, hid_dim), nn.ReLU(), nn.Linear(hid_dim, 4)) for _ in range(n_exp)]
                )

            def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
                gates = torch.softmax(self.router(x), dim=-1)
                expert_outs = torch.stack([e(x) for e in self.experts], dim=1)
                out = torch.sum(gates.unsqueeze(-1) * expert_outs, dim=1)
                return out, gates

        model = TinyMoE()
        opt = torch.optim.AdamW(model.parameters(), lr=lr)
        start_step = 0
        if resume_checkpoint and resume_checkpoint.exists():
            state = torch.load(resume_checkpoint, map_location="cpu", weights_only=True)
            model.load_state_dict(state["model"])
            start_step = int(state.get("step", 0))

        gen = torch.Generator().manual_seed(seed + 100)
        x_all = torch.randn(320, in_dim, generator=gen)
        w_true = torch.randn(in_dim, 4, generator=gen)
        y_all = torch.argmax(x_all @ w_true, dim=-1)
        x_train, y_train = x_all[:220], y_all[:220]
        x_val, y_val = x_all[220:], y_all[220:]

        loss_fn = nn.CrossEntropyLoss()
        ckpt_file = work_dir / "supermix_moe_latest.pt"
        t0 = time.perf_counter()
        last_train_loss = 0.0
        val_loss = 0.0
        val_acc = 0.0
        ent = 0.0
        grad_norm = 0.0

        for step in range(start_step + 1, start_step + total_steps + 1):
            model.train()
            opt.zero_grad()
            logits, gates = model(x_train)
            loss = loss_fn(logits, y_train)
            if not torch.isfinite(loss):
                return AdapterRunResult(
                    success=False,
                    steps_completed=step - start_step,
                    duration_seconds=round(time.perf_counter() - t0, 3),
                    failure_reason="Numerical divergence (NaN/Inf in training loss).",
                )
            loss.backward()
            grad_norm = float(sum(p.grad.norm().item() ** 2 for p in model.parameters() if p.grad is not None) ** 0.5)
            opt.step()
            last_train_loss = float(loss.item())

            model.eval()
            with torch.no_grad():
                v_logits, v_gates = model(x_val)
                val_loss = float(loss_fn(v_logits, y_val).item())
                val_acc = float((torch.argmax(v_logits, dim=-1) == y_val).float().mean().item())
                mean_g = v_gates.mean(dim=0).clamp(min=1e-8)
                ent = float(-(mean_g * torch.log(mean_g)).sum().item() / max(1e-8, float(np.log(n_exp))))

            if step % max(1, total_steps // 10) == 0 or step == start_step + total_steps:
                torch.save({"model": model.state_dict(), "step": step}, ckpt_file)
                if step_callback:
                    step_callback(step, {"train_loss": last_train_loss, "val_loss": val_loss, "test_accuracy": val_acc}, ckpt_file)

        elapsed = max(1e-6, time.perf_counter() - t0)
        param_count = sum(p.numel() for p in model.parameters())
        telemetry = SupermixTelemetry(
            train_loss=last_train_loss,
            val_loss=val_loss,
            test_accuracy=val_acc,
            dataset_exposures=total_steps * len(x_train),
            grad_norm=grad_norm,
            learning_rate=lr,
            parameter_count=param_count,
            active_parameter_count=param_count,
            expert_utilisation_entropy=ent,
            throughput_samples_sec=(total_steps * len(x_train)) / elapsed,
            checkpoint_size_bytes=ckpt_file.stat().st_size if ckpt_file.exists() else 0,
        )
        return AdapterRunResult(
            success=True,
            steps_completed=total_steps,
            duration_seconds=round(elapsed, 3),
            metrics={
                "train_loss": round(last_train_loss, 6),
                "val_loss": round(val_loss, 6),
                "test_accuracy": round(val_acc, 6),
                "expert_utilisation_entropy": round(ent, 6),
            },
            metric_definitions=self.spec.metric_mappings,
            supermix_telemetry=telemetry,
            checkpoint_path=str(ckpt_file),
            checkpoint_format="torch_weights_only",
        )


class AdapterRegistry:
    """Central registry of experiment adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[str, BaseAdapter] = {}
        self.register(OriginalRepoPythonAdapter())
        self.register(SonapseConnectomeAdapter())
        self.register(SupermixMoEAdapter())
        from nexus_research.browser_adapter import PlaywrightHTMLAdapter

        self.register(PlaywrightHTMLAdapter())

    def register(self, adapter: BaseAdapter) -> None:
        self._adapters[adapter.spec.adapter_name] = adapter

    def get(self, name: str) -> Optional[BaseAdapter]:
        return self._adapters.get(name)

    def list_specs(self) -> List[AdapterSpec]:
        return [a.spec for a in self._adapters.values()]

    def validate_all(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for a in self._adapters.values():
            ok, msg = a.validate()
            out.append({"adapter": a.spec.adapter_name, "programme": a.spec.programme.value, "valid": ok, "message": msg})
        return out
