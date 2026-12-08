"""
Deterministic checks on added lines of the diff.

Each check produces a Finding that the model cannot remove and that sets clean=false.
These findings are merged with the model's findings; duplicates by path and line are dropped.
"""

import re

from groundskeeper.types import Finding


def parse_added_lines(diff: str) -> list[tuple[str, int, str]]:
    """
    Parse diff and extract (file_path, line_number, line_content) for all added lines.
    
    Returns a list of (path, line_number, content) tuples for lines starting with '+'.
    """
    results = []
    current_file = None
    current_line = 0
    
    for line in diff.split("\n"):
        # Track which file we're in
        if line.startswith("diff --git "):
            match = re.search(r"b/(.+)$", line)
            if match:
                current_file = match.group(1)
                current_line = 0
        # Track line numbers from hunk headers
        elif line.startswith("@@ "):
            match = re.search(r"\+(\d+)", line)
            if match:
                current_line = int(match.group(1))
        # Capture added lines
        elif line.startswith("+") and not line.startswith("+++"):
            if current_file:
                results.append((current_file, current_line, line[1:]))
                current_line += 1
        # Non-added lines still increment the line counter
        elif not line.startswith("-") and current_file:
            current_line += 1
    
    return results


def check_try_catch(path: str, line_num: int, content: str) -> Finding | None:
    """Check for try/catch blocks."""
    if re.search(r"\btry\s*\{", content):
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=line_num,
            flows=[],
            intent="Added try/catch block",
            if_ships="Breaks core error detection (ErrorClassifier)",
            why="try/catch blocks swallow errors that the core's automatic error detection relies on. Let errors propagate.",
            fix_direction="Remove the try/catch. Use core step() for UI failures; let payload errors propagate.",
            always_flag="no try/catch",
            axis="standards",
        )
    return None


def check_throw_new_error(path: str, line_num: int, content: str) -> Finding | None:
    """Check for 'throw new Error(' which should be AuditError."""
    if re.search(r'throw\s+new\s+Error\s*\(', content):
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=line_num,
            flows=[],
            intent="Throws plain Error instead of AuditError",
            if_ships="Core cannot classify the failure type; monitoring breaks",
            why="Bridge helpers must throw AuditError(message, description, recommendedAction, type), not plain Error.",
            fix_direction="Replace with AuditError from appt-bridge-core.",
            always_flag="throw AuditError, never plain Error",
            axis="standards",
        )
    return None


def check_original_request(path: str, line_num: int, content: str) -> Finding | None:
    """Check for originalRequest usage in src/helpers."""
    if "src/helpers" in path and "originalRequest" in content:
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=line_num,
            flows=[],
            intent="Reads originalRequest in a helper",
            if_ships="Breaks on Payload 2.0 requests (uses legacy-only fields)",
            why="Helpers must read only details.* and details.payload.* from _derived (RequestFormatter output), not originalRequest.",
            fix_direction="Replace with the formatter-mapped field from details.payload.*",
            always_flag="Payload 2.0 / derived only",
            axis="standards",
        )
    return None


def check_css_hash(path: str, line_num: int, content: str) -> Finding | None:
    """Check for CSS-module hashes in selector strings."""
    # Look for patterns like "Login_x__JimVZ" or "body-form___1WAkm"
    if re.search(r'["\'].*[a-zA-Z_-]+___[a-zA-Z0-9]+|[a-zA-Z_-]+__[a-zA-Z0-9]{5,}', content):
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=line_num,
            flows=[],
            intent="Selector contains CSS-module hash",
            if_ships="Breaks when the site rebuilds and hashes change",
            why="Selectors must use stable labels, roles, or placeholders, not generated CSS-module hashes (Login_x__JimVZ, body-form___1WAkm).",
            fix_direction="Replace with a stable selector: role, placeholder, or parent scope.",
            always_flag="hashed CSS classes",
            axis="standards",
        )
    return None


def check_isvisible_timeout(path: str, line_num: int, content: str) -> Finding | None:
    """Check for isVisible({ with timeout."""
    if re.search(r'isVisible\s*\(\s*\{', content):
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=line_num,
            flows=[],
            intent="Uses isVisible({timeout})",
            if_ships="Timeout is ignored; instant check can miss slow-loading elements",
            why="isVisible({timeout}) ignores the timeout parameter. Use waitFor({state: 'visible', timeout}) instead.",
            fix_direction="Replace with locator.waitFor({state: 'visible', timeout: N})",
            always_flag="isVisible({timeout}) ignores timeout",
            axis="standards",
        )
    return None


def check_falsy_coercion(path: str, line_num: int, content: str, is_core_repo: bool) -> Finding | None:
    """Check for || null/0/'' on number/boolean fields."""
    # Look for patterns like "|| null", "|| 0", "|| ''" on suspicious variable names
    suspicious_names = ["temperature", "pallet", "count", "qty", "quantity", "weight", "min", "max"]
    
    if re.search(r'\|\|\s*(null|0|\'\'|"")', content):
        # Check if any suspicious name appears in the same line or nearby context
        for name in suspicious_names:
            if name.lower() in content.lower():
                severity = "blocker" if is_core_repo else "high"
                return Finding(
                    type="blatant",
                    severity=severity,
                    path=path,
                    line=line_num,
                    flows=[],
                    intent=f"Falsy coercion on {name} field",
                    if_ships=f"Turns valid 0 into null; downstream services reject the request",
                    why=f"|| null / || 0 / || '' on {name} turns valid zero/false into null. Source: core requestFormatter temperature turns 0F to null, then Arrivy throws 'temperature required'.",
                    fix_direction=f"Check for undefined/null explicitly; preserve 0/{name} as a valid value.",
                    always_flag="falsy-zero coercion",
                    axis="standards",
                )
    return None


def check_new_test_files(path: str) -> Finding | None:
    """Check for new test/spec files."""
    if any(pattern in path for pattern in [".test.ts", ".spec.ts", "/tests/", "/__tests__/"]):
        return Finding(
            type="blatant",
            severity="high",
            path=path,
            line=None,
            flows=[],
            intent="Adds a new test file",
            if_ships="Test files do not belong in bridge PRs",
            why="New test/spec files must not be committed to bridge repos. Tests belong in the core or in local-only scripts.",
            fix_direction="Remove the test file from the commit. Run tests locally only.",
            always_flag="new test files",
            axis="standards",
        )
    return None


def check_workflow_hide_failure(path: str, line_num: int, content: str) -> Finding | None:
    """Check for || true or retry-ending-in-echo in workflow files."""
    if ".github/workflows" not in path:
        return None
    
    if "|| true" in content:
        return Finding(
            type="blatant",
            severity="medium",
            path=path,
            line=line_num,
            flows=[],
            intent="Workflow step uses || true",
            if_ships="Hides failed commands; deployment can succeed when the real command failed",
            why="|| true or retry loops ending in echo suppress exit codes. The workflow reports success even when the actual command failed.",
            fix_direction="Remove || true. Let the step fail when the command fails. Use set -e if missing.",
            always_flag="deploy-hides-failure",
            axis="standards",
        )
    
    # Check for retry loops ending in echo (simplified heuristic)
    if re.search(r'(retry|while|for).*echo', content, re.IGNORECASE):
        return Finding(
            type="blatant",
            severity="medium",
            path=path,
            line=line_num,
            flows=[],
            intent="Retry step ends in echo",
            if_ships="Hides failed commands; deployment reports success when retries exhausted",
            why="Retry wrapper ending in echo suppresses the real exit code. The workflow reports success even when all retries failed.",
            fix_direction="Remove the echo or propagate the actual command exit code.",
            always_flag="deploy-hides-failure",
            axis="standards",
        )
    
    return None


def check_new_secrets(path: str, line_num: int, content: str) -> Finding | None:
    """Check for new secret-looking strings outside package.json and lockfiles."""
    # Skip package.json and lockfiles
    if path.endswith(("package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml")):
        return None
    
    secret_patterns = [
        (r'ghp_[a-zA-Z0-9]{36}', "GitHub personal access token"),
        (r'github_pat_[a-zA-Z0-9_]{82}', "GitHub fine-grained token"),
        (r'AKIA[0-9A-Z]{16}', "AWS access key"),
        (r'-----BEGIN [A-Z ]+ PRIVATE KEY-----', "Private key"),
    ]
    
    for pattern, name in secret_patterns:
        if re.search(pattern, content):
            return Finding(
                type="security",
                severity="high",
                path=path,
                line=line_num,
                flows=[],
                intent=f"Adds {name} in source",
                if_ships="Leaks credentials in git history",
                why=f"Secret detected: {name}. Secrets must not be committed to source files (outside package.json/lockfiles).",
                fix_direction="Remove the secret. Use environment variables or secrets management.",
                always_flag="secrets in source",
                axis="standards",
            )
    
    return None


def run_hard_rules(diff: str, is_core_repo: bool = False) -> list[Finding]:
    """
    Run all deterministic checks on added lines of the diff.
    
    Returns a list of Findings. The caller merges these with model findings
    and deduplicates by (path, line).
    """
    findings = []
    added_lines = parse_added_lines(diff)
    
    # Track which files are new (all lines are additions)
    file_line_counts = {}
    for path, _, _ in added_lines:
        file_line_counts[path] = file_line_counts.get(path, 0) + 1
    
    # Check for new test files (file-level check)
    checked_files = set()
    for path, _, _ in added_lines:
        if path not in checked_files:
            checked_files.add(path)
            # Only flag if it looks like a completely new file (many added lines)
            if file_line_counts[path] > 5:
                finding = check_new_test_files(path)
                if finding:
                    findings.append(finding)
    
    # Run line-level checks
    for path, line_num, content in added_lines:
        checks = [
            check_try_catch(path, line_num, content),
            check_throw_new_error(path, line_num, content),
            check_original_request(path, line_num, content),
            check_css_hash(path, line_num, content),
            check_isvisible_timeout(path, line_num, content),
            check_falsy_coercion(path, line_num, content, is_core_repo),
            check_workflow_hide_failure(path, line_num, content),
            check_new_secrets(path, line_num, content),
        ]
        
        for finding in checks:
            if finding:
                findings.append(finding)
    
    return findings


def merge_findings(model_findings: list[Finding], hard_findings: list[Finding]) -> list[Finding]:
    """
    Merge model and hard-rule findings, dropping duplicates by (path, line).
    
    Hard-rule findings take precedence over model findings at the same location.
    """
    # Build a set of (path, line) tuples from hard findings
    hard_locations = {(f.path, f.line) for f in hard_findings if f.path and f.line}
    
    # Keep all hard findings
    merged = list(hard_findings)
    
    # Add model findings that don't overlap
    for f in model_findings:
        if not (f.path and f.line) or (f.path, f.line) not in hard_locations:
            merged.append(f)
    
    return merged
