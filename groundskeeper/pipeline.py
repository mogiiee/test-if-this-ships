import logging
import re

import httpx
from pydantic import ValidationError

from groundskeeper.claude import COMPACT_JSON_RETRY, complete_json, extract_json
from groundskeeper.context_load import load_grass_context
from groundskeeper.core_fetch import (
    fetch_core_snapshot,
    format_core_for_prompt,
    parse_core_version_from_package_json,
)
from groundskeeper.env import get_settings
from groundskeeper.github_client import learned_access_token
from groundskeeper.hard_rules import merge_findings, run_hard_rules
from groundskeeper.learned import load_learned
from groundskeeper.spec import load_spec_text
from groundskeeper.types import Finding, PipelineOut, PrBundle, ReviewResult, TriageResult

log = logging.getLogger("if-this-ships")


def extract_function_names_from_diff(diff: str) -> list[str]:
    """
    Extract function names from changed lines in the diff.
    
    Looks for patterns like:
    - export function fnName(
    - async function fnName(
    - function fnName(
    - const fnName = (
    - fnName: (
    """
    function_names = []
    
    for line in diff.split("\n"):
        # Only look at added/modified lines
        if not line.startswith("+"):
            continue
        
        # Look for function declarations
        patterns = [
            r'export\s+(?:async\s+)?function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'(?:async\s+)?function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'(?:const|let|var)\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*=\s*(?:async\s*)?\(',
            r'([a-zA-Z_$][a-zA-Z0-9_$]*)\s*:\s*\(',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, line)
            function_names.extend(matches)
    
    # Deduplicate and limit
    return list(dict.fromkeys(function_names))


def extract_exported_symbols_from_diff(diff: str) -> list[str]:
    """
    Extract exported symbols from changed lines in a core PR diff.
    
    Looks for:
    - export function fnName
    - export const varName
    - export class ClassName
    - export { symbol1, symbol2 }
    """
    symbols = []
    
    for line in diff.split("\n"):
        # Only look at added/modified lines
        if not line.startswith("+"):
            continue
        
        # Look for export patterns
        patterns = [
            r'export\s+(?:async\s+)?function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'export\s+(?:const|let|var)\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'export\s+class\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'export\s+interface\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
            r'export\s+type\s+([a-zA-Z_$][a-zA-Z0-9_$]*)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, line)
            symbols.extend(matches)
        
        # Also handle: export { foo, bar }
        export_list = re.search(r'export\s*\{([^}]+)\}', line)
        if export_list:
            items = export_list.group(1).split(",")
            for item in items:
                name = item.strip().split()[0]  # Handle "foo as bar"
                if name:
                    symbols.append(name)
    
    # Deduplicate
    return list(dict.fromkeys(symbols))


async def search_github_code(
    client: httpx.AsyncClient, token: str, query: str
) -> tuple[list[dict], str | None]:
    """
    Search GitHub code and return results.
    
    Returns (results, error_message).
    If search fails, results is empty and error_message describes the failure.
    """
    try:
        r = await client.get(
            "https://api.github.com/search/code",
            params={"q": query, "per_page": 10},
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "if-this-ships",
            },
            timeout=30,
        )
        if r.status_code == 200:
            data = r.json()
            return data.get("items", []), None
        else:
            return [], f"GitHub search returned {r.status_code}"
    except Exception as e:
        return [], f"Search failed: {str(e)}"


async def scan_callers(
    client: httpx.AsyncClient, token: str, owner: str, repo: str, diff: str
) -> tuple[str, list[str]]:
    """
    Scan for callers of changed functions in the same repo.
    
    Returns (formatted_text, failures).
    failures is a list of error messages if any searches failed.
    """
    function_names = extract_function_names_from_diff(diff)
    if not function_names:
        return "", []
    
    # Limit to 20 searches total, up to 10 results per function
    function_names = function_names[:20]
    
    caller_sections = []
    failures = []
    search_count = 0
    
    for fn_name in function_names:
        if search_count >= 20:
            break
        
        query = f"{fn_name} repo:{owner}/{repo} language:typescript"
        results, error = await search_github_code(client, token, query)
        search_count += 1
        
        if error:
            failures.append(f"Could not search callers for {fn_name}: {error}")
            continue
        
        if results:
            # Take up to 10 call sites
            sites = []
            for item in results[:10]:
                path = item.get("path", "")
                repo_name = item.get("repository", {}).get("full_name", "")
                sites.append(f"  - {repo_name}:{path}")
            
            if sites:
                caller_sections.append(f"**{fn_name}** callers:\n" + "\n".join(sites))
    
    if caller_sections:
        formatted = "## Callers outside the diff\n\n" + "\n\n".join(caller_sections)
        return formatted, failures
    
    return "", failures


async def scan_core_blast_radius(
    client: httpx.AsyncClient, token: str, diff: str
) -> tuple[str, list[str]]:
    """
    For core PRs, scan which bridge repos use the changed exported symbols.
    
    Returns (formatted_text, failures).
    failures is a list of error messages if any searches failed.
    """
    symbols = extract_exported_symbols_from_diff(diff)
    if not symbols:
        return "", []
    
    # Limit to 20 searches total
    symbols = symbols[:20]
    
    affected_repos = set()
    failures = []
    search_count = 0
    
    for symbol in symbols:
        if search_count >= 20:
            break
        
        query = f"{symbol} org:QdRepo path:src language:typescript"
        results, error = await search_github_code(client, token, query)
        search_count += 1
        
        if error:
            failures.append(f"Could not search blast radius for {symbol}: {error}")
            continue
        
        for item in results:
            repo_name = item.get("repository", {}).get("full_name", "")
            if repo_name and repo_name != "QdRepo/appt_bridge_core":
                affected_repos.add(repo_name)
    
    if affected_repos:
        repo_list = "\n".join(f"- {repo}" for repo in sorted(affected_repos))
        formatted = f"**Bridge repos that may be affected by this core change:**\n\n{repo_list}"
        return formatted, failures
    
    return "", failures


SEVERITY_RANK = {"blocker": 0, "high": 1, "medium": 2, "low": 3}
SEVERITY_HEADING = {
    "blocker": "Blockers",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}


def sort_findings(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: (SEVERITY_RANK.get(f.severity, 9), f.path or ""))


def only_low_findings(review: ReviewResult) -> bool:
    return bool(review.findings) and all(f.severity == "low" for f in review.findings)


def review_event(review: ReviewResult, is_core_pr: bool = False, missing_evidence: list[str] = []) -> str:
    if is_core_pr or missing_evidence:
        # Never APPROVE for Core PRs or incomplete evidence
        if review.clean or not review.findings:
            return "COMMENT"
        if any(f.severity in {"blocker", "high"} for f in review.findings):
            return "REQUEST_CHANGES"
        return "COMMENT"
    if review.clean or not review.findings:
        return "APPROVE"
    if any(f.severity in {"blocker", "high"} for f in review.findings):
        return "REQUEST_CHANGES"
    return "COMMENT"


def finding_axis(f: Finding) -> str:
    if f.axis == "spec" or f.type == "spec" or f.spec_kind:
        return "spec"
    return "standards"


_SPEC_KIND_TITLE = {
    "missing": "asked, missing",
    "creep": "not asked",
    "wrong": "asked, wrong",
}


def format_finding_line(f: Finding) -> str:
    loc = f"`{f.path}:{f.line}`" if f.path and f.line else (f"`{f.path}`" if f.path else "")
    title = f.always_flag or (
        _SPEC_KIND_TITLE.get(f.spec_kind or "", "") if finding_axis(f) == "spec" else ""
    ) or f.type
    where = f" in {loc}" if loc else ""
    bits = [f"**{title}**{where}", f.why]
    if f.fix_direction:
        bits.append(f"Fix: {f.fix_direction}")
    return "\n\n".join(bits)


def format_inline_body(f: Finding) -> str:
    return format_finding_line(f)


def count_files_in_diff(diff: str) -> int:
    n = len(re.findall(r"^diff --git ", diff, flags=re.M))
    return n if n else (1 if diff.strip() else 0)


def prompt_diff(diff: str, limit: int) -> str:
    """Lockfiles blow the prompt budget; review the source, mention the lockfile only."""
    chunks = re.split(r"(?m)(?=^diff --git )", diff)
    kept, skipped = [], 0
    for chunk in chunks:
        first = chunk.split("\n", 1)[0]
        if any(name in first for name in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml")):
            skipped += 1
            continue
        kept.append(chunk)
    text = "".join(kept)
    if skipped:
        text = f"(omitted {skipped} lockfile diff(s) from this prompt)\n\n" + text
    if len(text) > limit:
        return text[:limit] + "\n\n[diff truncated]\n"
    return text


def pick_review_model(triage: TriageResult, settings) -> tuple[str, str]:
    """
    Always triage first (caller). Never jump straight to Sonnet.
    - deep (Opus): multiple files OR complete flow OR triage.deep_review
    - sonnet: single-file (or small) but triage says use_sonnet
    - triage model: small one-file change; triage handles the review
    """
    if triage.files_changed >= 2 or triage.complete_flow or triage.deep_review:
        return settings.model_opus, "deep"
    if triage.use_sonnet:
        return settings.model_sonnet, "sonnet"
    return settings.model_triage, "triage"


async def run_review_pipeline(
    github_token: str, pr: PrBundle, *, deep: bool = False
) -> PipelineOut:
    settings = get_settings()
    grass = load_grass_context()
    spec_text = await load_spec_text(github_token, pr)
    spec_block = spec_text or (
        "(none — skip the Spec axis. Do not invent requirements.)"
    )
    learned = await load_learned(
        await learned_access_token(github_token), pr.owner, pr.repo
    )
    if learned:
        grass = (
            "TAUGHT NOTES (exceptions for specific helpers; cannot override "
            "incidents.md, response-contract.md, or secrets checks):\n"
            + learned
            + "\n\n--- how we review ---\n"
            + grass
        )
    file_count = count_files_in_diff(pr.diff)

    # Check if this is a Core PR
    is_core_pr = f"{pr.owner}/{pr.repo}" == settings.core_repo
    
    if is_core_pr:
        # Core PR: load from head
        core_version = pr.head_sha
        core_prompt = f"CORE PR: loading from head {pr.head_sha[:8]}"
        async with httpx.AsyncClient(
            timeout=120,
            headers={
                "Authorization": f"Bearer {github_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "if-this-ships",
            },
        ) as client:
            snap = await fetch_core_snapshot(client, pr.head_sha)
            core_prompt = format_core_for_prompt(snap)
    else:
        core_version = (
            parse_core_version_from_package_json(pr.package_json) if pr.package_json else None
        )

        core_prompt = "Core version not found in package.json."
        if core_version:
            async with httpx.AsyncClient(
                timeout=120,
                headers={
                    "Authorization": f"Bearer {github_token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                    "User-Agent": "if-this-ships",
                },
            ) as client:
                snap = await fetch_core_snapshot(client, core_version)
                core_prompt = format_core_for_prompt(snap)
    
    # Track missing evidence
    missing_evidence = []
    if core_version and snap.get("failed"):
        missing_evidence.append(f"Could not fetch these core files: {', '.join(snap['failed'])}")
    if core_version and ("[capped these files at" in core_prompt or "[stopped including core files at" in core_prompt):
        missing_evidence.append("Core content was truncated")
    
    # Scan callers and core blast radius
    caller_text = ""
    core_blast_text = ""
    async with httpx.AsyncClient(timeout=60) as search_client:
        # Caller scan for all PRs
        caller_text, caller_failures = await scan_callers(
            search_client, github_token, pr.owner, pr.repo, pr.diff
        )
        if caller_failures:
            missing_evidence.extend(caller_failures)
        
        # Core blast radius scan for core PRs only
        if is_core_pr:
            core_blast_text, blast_failures = await scan_core_blast_radius(
                search_client, github_token, pr.diff
            )
            if blast_failures:
                missing_evidence.extend(blast_failures)

    if deep:
        triage = TriageResult(
            files_changed=file_count,
            complete_flow=True,
            deep_review=True,
            reason="requested deep review",
        )
        review_model, review_tier = settings.model_opus, "deep"
    else:
        triage_user = f"""PR: {pr.owner}/{pr.repo}#{pr.number}
Title: {pr.title}
Files changed (from diff): {file_count}

Diff (may be truncated):
{prompt_diff(pr.diff, 60_000)}

You are TRIAGE only. You do not skip. Return JSON only:
{{
  "files_changed": {file_count},
  "complete_flow": boolean,
  "deep_review": boolean,
  "use_sonnet": boolean,
  "reason": string,
  "risk_signals": string[],
  "touched_helpers": string[]
}}

Rules for your flags:
- complete_flow=true if the change alters a whole appointment path (auth/verify/create/change/cancel/logout/response routing), not a tiny local edit.
- deep_review=true if multiple files OR complete_flow OR systemic cross-helper risk. (Pipeline also forces deep when files_changed >= 2.)
- use_sonnet=true ONLY when deep_review is false AND a single-file change still needs more than a cheap pass (non-trivial logic). For tiny one-file edits, use_sonnet=false so triage model does the review.
- Prefer deep_review=false and use_sonnet=false for simple one-file changes."""

        triage_text, triage_model = complete_json(
            model=settings.model_triage,
            system="if this ships triage. JSON only. Never assume Sonnet runs by default.",
            user=triage_user,
            max_tokens=1024,
        )
        triage = TriageResult.model_validate(extract_json(triage_text))
        triage.files_changed = file_count
        if file_count >= 2:
            triage.deep_review = True
        if triage.complete_flow:
            triage.deep_review = True
        review_model, review_tier = pick_review_model(triage, settings)

    diff_limit = 150_000 if review_tier == "deep" else 100_000
    prepared_diff = prompt_diff(pr.diff, diff_limit)
    if "[diff truncated]" in prepared_diff:
        missing_evidence.append("Diff was truncated")
    
    schema = """{
  "summary": string,
  "change_class": "flow_change"|"refactor"|"feature"|"bugfix"|"html"|"config"|"test"|"other",
  "flows_touched": string[],
  "clean": boolean,
  "findings": [
    {
      "type": "blatant"|"flow_impact"|"hyperbrowser_risk"|"contract"|"security"|"info"|"spec",
      "severity": "blocker"|"high"|"medium"|"low",
      "path": string optional,
      "line": number optional,
      "flows": string[],
      "intent": string,
      "if_ships": string,
      "why": string,
      "fix_direction": string,
      "suggestion": string optional,
      "always_flag": string optional,
      "axis": "standards"|"spec",
      "spec_kind": "missing"|"creep"|"wrong" optional
    }
  ]
}"""

    if review_tier == "deep":
        review_user = f"""You are if this ships doing a DEEP review of an appointment-bridge PR.

Flag everything that is wrong, fragile, inconsistent, unused, or likely to break. No finding cap. Do not drop nits.
This is not the sparse `@if-this-ships review` pass. Walk every file in the diff. Do not stop at the first issue. Do not rubber-stamp.

You MUST look for and report, when present:
- Security: secrets, tokens, creds in logs, unsafe eval/URL, auth gaps
- Core / installed packages: APIs the diff calls vs core at {core_version or "unknown"}; package.json pin vs lockfile (e.g. v1.0.61 vs v1.0.59); what breaks if node_modules does not match
- Verify/create/change/auth/logout contracts (exists, isRequestChanged, rescheduleAllowed, fake REQUESTED/CONFIRMED)
- Fragile selectors, .first() / .nth(0), timezone-naive Date parsing, settle-then-read
- Unused or dead code in the diff
- Taught notes still win when they conflict

Hyperbrowser is a brand-new isolated browser every job. Do not warn about leftover login sessions.

## Rules (from context/)
{grass}

## Core at {core_version or "unknown"}
{core_prompt}

## Spec source
{spec_block}

## PR
{pr.owner}/{pr.repo}#{pr.number}
Title: {pr.title}
Body:
{pr.body or "(empty)"}

Triage: {triage.model_dump_json()}
Review tier: {review_tier}

## Diff
{prepared_diff}

{caller_text}

## Output rules
- Return JSON only matching:
{schema}
- Report every distinct issue. No cap. Worst first. Nits stay in the list as low.
- Set axis on every finding. Spec findings use type "spec" and spec_kind missing|creep|wrong, and quote the spec line in why. If the spec source is none, emit zero spec findings.
- Repo rules beat judgement smells. Do not flag what CI (types, lint, format, lockfile) would catch. Judgement smells are low only.
- Do not omit selector / Date / nth(0) / lockfile-pin issues because a bigger bug exists. Lockfile-pin vs package.json is not CI-only; still flag it.
- Taught notes win.
- summary: one Slack sentence of what this PR actually does.
- why / if_ships / fix_direction: one sentence each.
- clean=true only if you truly found nothing. If findings is non-empty, clean=false.
"""
        system = (
            "if this ships: exhaustive deep review. JSON only. "
            "Report every issue. Never drop nits to stay under a cap. "
            "Two sentences max per finding."
        )
        max_tokens = 16384
    else:
        review_user = f"""You are if this ships, an internal teammate reviewing an appointment-bridge PR.

Default is approve and shut up. Only speak when the diff *literally* breaks a hard rule.

Hyperbrowser is a brand-new isolated browser every job. Never warn about leftover login sessions.

## Rules (from context/)
{grass}

## Core at {core_version or "unknown"}
{core_prompt}

## Spec source
{spec_block}

## PR
{pr.owner}/{pr.repo}#{pr.number}
Title: {pr.title}
Body:
{pr.body or "(empty)"}

Triage: {triage.model_dump_json()}
Review tier: {review_tier}

## Diff
{prepared_diff}

{caller_text}

## Output rules
- Return JSON only matching:
{schema}
- Prefer clean=true and findings=[]. That is the correct answer for a reasonable helper PR.
- Set axis on every finding. Spec findings use type "spec" and spec_kind missing|creep|wrong, and quote the spec line in why. If the spec source is none, emit zero spec findings.
- Repo rules beat judgement smells. Do not flag what CI (types, lint, format, lockfile) would catch. Judgement smells are low only, and drop them first if you hit the cap.
- Taught notes win. If the team said a GitHub token in package.json / package-lock.json is fine on these private repos, do not flag it. Same for any other taught exception.
- Do not stretch always-flag-these. No try/catch in the diff → do not mention try/catch. Same for every other item.
- Do not flag incomplete wiring, portal copy guesses, missing REQ_OPT_NOT_FOUND, networkidle, AuditError for missing fields, or "bridge only has logout".
- summary: one Slack sentence.
- why / if_ships / fix_direction: one sentence each. No paragraphs.
- At most 3 findings. Spec + always-flag first. Drop the rest.
- suggestion only for a tiny patch.
- Worst first inside each axis: blocker, high, medium, low."""
        system = "if this ships: sparse. Approve when nothing is blatantly broken. JSON only. Two sentences max per finding. Do not invent work."
        max_tokens = 4096

    review_text, review_model_used = complete_json(
        model=review_model,
        system=system,
        user=review_user,
        max_tokens=max_tokens,
    )
    try:
        review = ReviewResult.model_validate(extract_json(review_text))
    except (ValidationError, ValueError):
        review = None
    # clean=false with nothing left means the only finding was the cut-off string.
    if review is None or (not review.clean and not review.findings):
        log.warning("review JSON was cut off; retrying compact")
        review_text, review_model_used = complete_json(
            model=review_model,
            system=system,
            user=review_user + COMPACT_JSON_RETRY,
            max_tokens=max_tokens,
        )
        review = ReviewResult.model_validate(extract_json(review_text))
    # Run deterministic hard rules and merge with model findings
    hard_findings = run_hard_rules(pr.diff, is_core_repo=is_core_pr)
    if hard_findings:
        review.findings = merge_findings(review.findings, hard_findings)
        review.clean = False
    
    if review_tier == "deep":
        if review.findings:
            review.clean = False
            review.findings = sort_findings(review.findings)
        else:
            review.findings = []
    elif review.clean:
        review.findings = []
    else:
        review.findings = sort_findings(review.findings)

    models = {"review": review_model_used}
    if review_tier != "deep":
        models["triage"] = triage_model
    else:
        models["triage"] = "skipped"
    return PipelineOut(
        triage=triage,
        review=review,
        core_version=core_version,
        models=models,
        review_tier=review_tier,
        is_core_pr=is_core_pr,
        missing_evidence=missing_evidence,
        core_blast_radius=core_blast_text,
    )


def format_review_markdown(out: PipelineOut) -> str:
    review = out.review
    lines = [
        "## if this ships",
        "",
        review.summary.strip(),
    ]
    
    # CORE ALERT for Core PRs
    if out.is_core_pr:
        lines += [
            "",
            "### CORE ALERT",
            "",
            "This PR modifies appt-bridge-core. Every bridge depends on core. Blast radius: all appointment automation. This review can never APPROVE a core change.",
            "",
        ]
        if out.core_blast_radius:
            lines += [out.core_blast_radius, ""]
    
    # Missing evidence warning
    if out.missing_evidence:
        lines += [
            "",
            "### Could not verify",
            "",
            "Incomplete evidence:",
        ]
        for item in out.missing_evidence:
            lines.append(f"- {item}")
        lines.append("")
        lines.append("Cannot APPROVE without complete evidence.")
        lines.append("")
    
    if review.clean or not review.findings:
        if out.is_core_pr or out.missing_evidence:
            lines += ["", "No other findings. Cannot APPROVE (see above)."]
        else:
            lines += ["", "Nothing here that would break a job. Approved."]
        return "\n".join(lines)

    if only_low_findings(review):
        if out.is_core_pr or out.missing_evidence:
            lines += ["", "These are low notes. Cannot APPROVE (see above)."]
        else:
            lines += ["", "Approved. These are low notes and do not block merge."]
    elif review_event(review, out.is_core_pr, out.missing_evidence) == "APPROVE":
        lines += ["", "Approved. None of this blocks merge."]

    for axis, heading in (("spec", "Spec"), ("standards", "Standards")):
        group = [f for f in review.findings if finding_axis(f) == axis]
        if not group:
            continue
        lines += ["", f"### {heading}", ""]
        current = None
        for f in sort_findings(group):
            sev = SEVERITY_HEADING.get(f.severity, f.severity)
            if sev != current:
                current = sev
                lines += [f"**{sev}**", ""]
            lines.append(format_finding_line(f))
            if f.suggestion:
                lines += ["", "```suggestion", f.suggestion, "```"]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
