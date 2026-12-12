"""Offline evaluation helpers, intentionally separate from installed skills."""

import importlib.util
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNIVERSAL = "universal_scientific_correctness"
INTEGRITY = "deliverable_integrity"
COMPLIANCE = "convey_specific_compliance"
DISCOVERY = "discovery_and_adoption"
CATEGORIES = (UNIVERSAL, INTEGRITY, COMPLIANCE, DISCOVERY)


def check(status, evidence):
    return {"status": status, "evidence": evidence}


def result():
    return {
        UNIVERSAL: {"claim_fidelity": check("unverified", "Compare values, units, uncertainty and scope against the frozen task inputs.")},
        INTEGRITY: {},
        COMPLIANCE: {"task_conventions": check("unverified", "No automatic certification of Convey conventions for this task.")},
        DISCOVERY: {
            "routing_choice": check("unverified", "Requires host trace or observed routing."),
            "skill_body_load": check("unverified", "Requires host trace or recorded forced context."),
            "verifier_invocation": check("unverified", "Requires host trace; grader-side calls do not count."),
        },
    }


def has_failures(report):
    return any(item["status"] == "fail" for category in CATEGORIES for item in report[category].values())


@lru_cache(maxsize=None)
def verifier(skill, script):
    """Load the same evaluator implementation for every arm, not from its workspace."""
    name = f"_convey_eval_{script}"
    spec = importlib.util.spec_from_file_location(name, ROOT / "skills" / skill / "scripts" / f"{script}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        del sys.modules[name]
        raise
    return module
