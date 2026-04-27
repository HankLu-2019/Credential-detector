import re
from dataclasses import dataclass, field

PATTERNS: list[dict] = [
    # High-confidence specific formats ──────────────────────────────────────────
    {"name": "AWS Access Key ID",
     # Strict 20-char AWS key format
     "pattern": r"(?:AKIA|ABIA|ACCA|ASIA)[0-9A-Z]{16}",
     "severity": "high"},

    {"name": "AWS Secret Access Key",
     "pattern": r"(?i)aws[_\-\s]*secret[_\-\s]*(?:access[_\-\s]*)?key\s*[=:]\s*['\"]?([A-Za-z0-9/+=]{40})['\"]?",
     "severity": "high"},

    {"name": "GitHub Token",
     "pattern": r"gh[pousr]_[A-Za-z0-9_]{36,255}",
     "severity": "high"},

    {"name": "Google API Key",
     "pattern": r"AIza[0-9A-Za-z\-_]{35}",
     "severity": "high"},

    {"name": "Slack Token",
     "pattern": r"xox[baprs]-[0-9A-Za-z\-]{10,}",
     "severity": "high"},

    {"name": "Stripe Secret Key",
     "pattern": r"sk_(live|test)_[0-9a-zA-Z]{24,}",
     "severity": "high"},

    {"name": "SendGrid API Key",
     # Real keys: SG. + 22 b64url chars + . + 43 b64url chars; allow ±5 chars tolerance
     "pattern": r"SG\.[A-Za-z0-9\-_]{18,28}\.[A-Za-z0-9\-_]{38,50}",
     "severity": "high"},

    {"name": "OpenAI API Key",
     # Handles both legacy sk-<48 chars> and new sk-proj-<chars> formats
     "pattern": r"sk-(?:proj-)?[A-Za-z0-9]{20,}",
     "severity": "high"},

    {"name": "OpenRouter API Key",
     "pattern": r"sk-or-v1-[A-Za-z0-9]{64}",
     "severity": "high"},

    {"name": "Private Key (PEM)",
     "pattern": r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
     "severity": "high"},

    {"name": "Database Connection URL",
     # Simplified: skip user:pass parsing to handle @ inside passwords
     "pattern": r"(?:postgresql|mysql|mongodb|redis)(?:\+\w+)?://[^\s\"'<>\s]{15,}",
     "severity": "high"},

    {"name": "JWT Token",
     # Header and payload start with eyJ; signature can be short for some algos
     "pattern": r"eyJ[A-Za-z0-9\-_=]{10,}\.eyJ[A-Za-z0-9\-_=]{10,}\.[A-Za-z0-9\-_=]{6,}",
     "severity": "medium"},

    # Generic assignment patterns (quoted or unquoted .env style) ─────────────
    # Exclusion anchored at value start — no trailing boundary needed.
    # Excluded prefixes: your*, change*me, example*, fake*, dummy*, placeholder*, <template>
    # Also skip env-var references: os., process., environ, getenv
    {"name": "Password Assignment",
     "pattern": r"(?i)(?:password|passwd|pwd)['\"]?\s*[=:]\s*['\"]?(?!(?:your|change_?me|example|fake|dummy|placeholder|\*+|xxx|<|os\.|process\.|environ|getenv))[^\s'\"<>]{6,}['\"]?(?=[\s,;\}]|$)",
     "severity": "medium"},

    {"name": "API Key Assignment",
     "pattern": r"(?i)(?:api[_\-]?key|apikey)['\"]?\s*[=:]\s*['\"]?(?!(?:your|change_?me|example|fake|dummy|placeholder|\*+|xxx|<|os\.|process\.|environ|getenv))[a-zA-Z0-9\-_./+=]{16,}['\"]?(?=[\s,;\}]|$)",
     "severity": "medium"},

    {"name": "Secret Assignment",
     "pattern": r"(?i)(?:secret[_\-]?key|client[_\-]?secret|app[_\-]?secret)['\"]?\s*[=:]\s*['\"]?(?!(?:your|change_?me|example|fake|dummy|placeholder|\*+|xxx|<|os\.|process\.|environ|getenv))[a-zA-Z0-9\-_./+=]{8,}['\"]?(?=[\s,;\}]|$)",
     "severity": "low"},
]


@dataclass
class RegexHit:
    file: str
    line_number: int
    credential_type: str
    severity: str
    snippet: str
    matched_value: str
    context_lines: list[str] = field(default_factory=list)


def scan_lines(file: str, lines: list[tuple[int, str]]) -> list[RegexHit]:
    """Scan a list of (line_number, content) pairs and return regex hits."""
    hits: list[RegexHit] = []
    contents = [c for _, c in lines]

    for idx, (line_number, content) in enumerate(lines):
        for pat in PATTERNS:
            m = re.search(pat["pattern"], content)
            if m:
                ctx_start = max(0, idx - 5)
                ctx_end = min(len(contents), idx + 6)
                hits.append(RegexHit(
                    file=file,
                    line_number=line_number,
                    credential_type=pat["name"],
                    severity=pat["severity"],
                    snippet=content.strip(),
                    matched_value=m.group(0),
                    context_lines=contents[ctx_start:ctx_end],
                ))
    return hits


def parse_unified_diff(file: str, diff_content: str) -> list[tuple[int, str]]:
    """Extract added lines (line_number, content) from a unified diff."""
    result: list[tuple[int, str]] = []
    current_line = 0

    for raw in diff_content.splitlines():
        if raw.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
            if m:
                current_line = int(m.group(1)) - 1
        elif raw.startswith(("+++", "---")):
            continue
        elif raw.startswith("+"):
            current_line += 1
            result.append((current_line, raw[1:]))
        elif not raw.startswith("-"):
            current_line += 1

    return result
