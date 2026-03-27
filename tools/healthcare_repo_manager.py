"""Audit utilities for Healthcare-AI repository quality checks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
EXPECTED_COLLECTIONS = {
    "billing_fraud_claims",
    "chronic_disease_mgmt",
    "clinical_diagnosis_prognosis",
    "drug_discovery_genomics",
    "healthcare_ethics_bias",
    "hospital_ops_efficiency",
    "medical_imaging_cv",
    "mental_health_analytics",
    "patient_engagement_monitoring",
    "public_health_epidemiology",
}
REQUIRED_STEPS = [f"## Step {index} " for index in range(11)]
REQUIRED_NOTEBOOK_MARKERS = [
    "**Prerequisites:**",
    "**What You Will Learn:**",
    "**Estimated time:**",
    "Alt-Text:",
    "## References",
    "## Step 6 — Baseline Establishment",
    "## Step 8 — Interpretability & Explainability",
    "## Step 9 — Operational Application",
    "## Step 10 — Summary & Reflection",
]


def _load_notebook(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _joined_cell_text(notebook: dict, cell_type: str) -> str:
    collected: list[str] = []
    for cell in notebook["cells"]:
        if cell["cell_type"] == cell_type:
            source = cell.get("source", [])
            if isinstance(source, list):
                collected.append("".join(source))
            else:
                collected.append(source)
    return "\n".join(collected)


def audit_notebook(path: Path) -> list[str]:
    notebook = _load_notebook(path)
    markdown_text = _joined_cell_text(notebook, "markdown")
    code_text = _joined_cell_text(notebook, "code")
    issues: list[str] = []

    if not 20 <= len(notebook["cells"]) <= 40:
        issues.append(f"{path}: expected 20-40 cells, found {len(notebook['cells'])}")

    for marker in REQUIRED_STEPS:
        if marker not in markdown_text:
            issues.append(f"{path}: missing step marker `{marker.strip()}`")

    for marker in REQUIRED_NOTEBOOK_MARKERS:
        if marker not in markdown_text:
            issues.append(f"{path}: missing notebook marker `{marker}`")

    if "warnings.filterwarnings('ignore')" in code_text or 'warnings.filterwarnings("ignore")' in code_text:
        issues.append(f"{path}: blanket warnings suppression found")

    if "RANDOM_SEED = 42" not in code_text:
        issues.append(f"{path}: missing deterministic random seed declaration")

    if "feature_columns" not in code_text:
        issues.append(f"{path}: missing feature engineering handoff")

    if (
        "baseline_model" not in code_text
        and "baseline_segment" not in code_text
        and "baseline_alert" not in code_text
        and "baseline_label" not in code_text
        and "keyword_baseline" not in code_text
    ):
        issues.append(f"{path}: missing baseline artifact")

    if "advanced_model" not in code_text:
        issues.append(f"{path}: missing advanced model artifact")

    if "Scenario" not in code_text and "scenario_" not in code_text and "review_queue" not in code_text and "release_options" not in code_text:
        issues.append(f"{path}: missing operational application output")

    return issues


def audit_collection(collection_dir: Path) -> list[str]:
    issues: list[str] = []
    notebooks = sorted(collection_dir.glob("*.ipynb"))
    readme_path = collection_dir / "readme"

    if len(notebooks) != 5:
        issues.append(f"{collection_dir}: expected 5 notebooks, found {len(notebooks)}")

    if not readme_path.exists():
        issues.append(f"{collection_dir}: missing collection readme")
        return issues

    readme_text = readme_path.read_text(encoding="utf-8")
    if "## Notebooks" not in readme_text:
        issues.append(f"{readme_path}: missing notebooks section")

    for notebook_path in notebooks:
        if notebook_path.name not in readme_text:
            issues.append(f"{readme_path}: missing notebook reference `{notebook_path.name}`")

    return issues


def audit_repo() -> int:
    issues: list[str] = []
    collection_dirs = {path.name for path in BASE_DIR.iterdir() if path.is_dir() and path.name != "tools"}

    if collection_dirs != EXPECTED_COLLECTIONS:
        missing = EXPECTED_COLLECTIONS - collection_dirs
        extra = collection_dirs - EXPECTED_COLLECTIONS
        if missing:
            issues.append(f"Missing expected collections: {sorted(missing)}")
        if extra:
            issues.append(f"Unexpected extra collections: {sorted(extra)}")

    total_notebooks = 0
    for collection_name in sorted(EXPECTED_COLLECTIONS):
        collection_dir = BASE_DIR / collection_name
        if not collection_dir.exists():
            continue
        issues.extend(audit_collection(collection_dir))
        notebook_paths = sorted(collection_dir.glob("*.ipynb"))
        total_notebooks += len(notebook_paths)
        for notebook_path in notebook_paths:
            issues.extend(audit_notebook(notebook_path))

    if total_notebooks != 50:
        issues.append(f"Expected 50 notebooks across Healthcare-AI, found {total_notebooks}")

    top_readme = BASE_DIR / "README.md"
    if not top_readme.exists():
        issues.append("Missing Healthcare-AI/README.md")
    else:
        readme_text = top_readme.read_text(encoding="utf-8")
        for marker in [
            "Sector-Agnostic AI Course Quality Standard",
            "## Quality Contract",
            "## Standard Notebook Pattern",
            "## Quality Audit",
        ]:
            if marker not in readme_text:
                issues.append(f"{top_readme}: missing `{marker}`")

    if issues:
        print("Healthcare-AI audit failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Healthcare-AI audit passed.")
    print(f"Collections: {len(EXPECTED_COLLECTIONS)}")
    print(f"Notebooks: {total_notebooks}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Healthcare-AI structure.")
    parser.add_argument("command", nargs="?", default="audit", choices=["audit"])
    args = parser.parse_args()

    if args.command == "audit":
        raise SystemExit(audit_repo())


if __name__ == "__main__":
    main()
