"""
Evaluation suite: recall ≥ 98%, precision ≥ 90%

Stage 1  — regex only          : tests recall (must catch ≥ 98% of TP)
Stage 2  — regex + mocked LLM  : tests precision (≥ 90% of flagged items are real)
Full run — real LLM (async)    : validates a 20-sample cross-section end-to-end
"""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.core.regex_engine import scan_lines
from app.core.llm_scanner import confirm_findings
from tests.data.samples import TRUE_POSITIVES, TRUE_NEGATIVES, Sample

RECALL_TARGET    = 0.98
PRECISION_TARGET = 0.90


# ─── helpers ─────────────────────────────────────────────────────────────────

def _regex_hits(sample: Sample) -> bool:
    """Return True if at least one regex pattern matches the sample line."""
    hits = scan_lines(sample.file, [(1, sample.content)])
    return len(hits) > 0


# ─── Stage 1: Regex recall ───────────────────────────────────────────────────

class TestStage1Recall:
    """Every true-positive must be flagged by the regex engine."""

    def test_individual_samples(self):
        missed = [s for s in TRUE_POSITIVES if not _regex_hits(s)]
        for s in missed:
            print(f"\n  MISSED  [{s.id}]  {s.expected_type}  |  {s.content[:80]}")
        recall = 1 - len(missed) / len(TRUE_POSITIVES)
        assert recall >= RECALL_TARGET, (
            f"Stage-1 recall {recall:.1%} < {RECALL_TARGET:.0%}  "
            f"({len(missed)} missed / {len(TRUE_POSITIVES)} total)"
        )

    def test_per_type_recall(self):
        """Ensure each credential type has ≥ 1 hit so no category is completely blind."""
        by_type: dict[str, list[Sample]] = {}
        for s in TRUE_POSITIVES:
            by_type.setdefault(s.expected_type, []).append(s)

        blind_types = []
        for ctype, samples in by_type.items():
            hits = sum(1 for s in samples if _regex_hits(s))
            if hits == 0:
                blind_types.append(ctype)

        assert not blind_types, f"Zero recall for types: {blind_types}"


# ─── Stage 1: Regex specificity (before LLM) ────────────────────────────────

class TestStage1Specificity:
    """Measure how many true-negatives already pass the regex filter.
    This is informational — Stage-2 (LLM) is expected to fix the rest.
    """

    def test_regex_does_not_fire_on_clear_negatives(self):
        clear_negatives = [s for s in TRUE_NEGATIVES if not s.regex_fires]
        false_alarms = [s for s in clear_negatives if _regex_hits(s)]
        for s in false_alarms:
            hits = scan_lines(s.file, [(1, s.content)])
            print(f"\n  FALSE ALARM  [{s.id}]  matched {[h.credential_type for h in hits]}  |  {s.content[:80]}")
        # These should ideally never fire — any fire is a regex FP we should fix
        assert len(false_alarms) == 0, (
            f"{len(false_alarms)} clear-negative samples fired the regex:\n"
            + "\n".join(f"  {s.id}: {s.content[:80]}" for s in false_alarms)
        )


# ─── Stage 2: Full pipeline (mocked LLM) ─────────────────────────────────────

def _make_llm_mock():
    """
    Realistic LLM mock:
    - Specific high-confidence patterns (AWS, GH, PEM, Stripe, …) → is_credential=True
    - Values containing test/fake/example/dummy/placeholder         → is_credential=False
    - Generic assignments with random-looking values                → is_credential=True
    """
    reject_keywords = {"test", "fake", "example", "dummy", "placeholder", "mock", "unit"}

    async def _side_effect(*, model, messages, **kwargs):
        import re as _re
        user_msg = next(m["content"] for m in messages if m["role"] == "user")
        # Only check the matched value line, not the full context (avoids false
        # rejects from hostnames like redis.example.com in connection strings)
        m = _re.search(r"Matched text: (.+)", user_msg)
        check_str = m.group(1).lower() if m else user_msg.lower()

        is_cred = not any(kw in check_str for kw in reject_keywords)

        result = json.dumps({
            "is_credential": is_cred,
            "severity": "high",
            "confidence": 0.95 if is_cred else 0.05,
            "reason": "mock",
        })

        choice = MagicMock()
        choice.message.content = result
        resp = MagicMock()
        resp.choices = [choice]

        async def _awaitable():
            return resp

        return await _awaitable()

    mock = MagicMock()
    mock.chat = MagicMock()
    mock.chat.completions = MagicMock()
    mock.chat.completions.create = AsyncMock(side_effect=_side_effect)
    return mock


class TestFullPipelineMocked:
    """Precision and recall of the full regex + LLM pipeline (LLM is mocked)."""

    @pytest.mark.asyncio
    async def test_precision_and_recall(self):
        mock_client = _make_llm_mock()

        async def _run_sample(sample: Sample) -> bool:
            """Return True if the pipeline keeps the sample as a finding."""
            hits = scan_lines(sample.file, [(1, sample.content)])
            if not hits:
                return False
            with (
                patch("app.core.llm_scanner._make_client", return_value=(mock_client, "mock-model")),
            ):
                results = await confirm_findings(hits)
            return any(r.get("is_credential", False) for r in results)

        tp_detected = 0
        fp_detected = 0

        for s in TRUE_POSITIVES:
            if await _run_sample(s):
                tp_detected += 1
            else:
                print(f"\n  RECALL MISS  [{s.id}]  {s.expected_type}  |  {s.content[:80]}")

        for s in TRUE_NEGATIVES:
            if await _run_sample(s):
                fp_detected += 1
                print(f"\n  FP           [{s.id}]  |  {s.content[:80]}")

        total_tp = len(TRUE_POSITIVES)
        total_tn = len(TRUE_NEGATIVES)
        recall    = tp_detected / total_tp
        precision = tp_detected / (tp_detected + fp_detected) if (tp_detected + fp_detected) > 0 else 0.0

        print(f"\n{'='*60}")
        print(f"  True positives : {total_tp}")
        print(f"  True negatives : {total_tn}")
        print(f"  TP detected    : {tp_detected}")
        print(f"  FP (leakage)   : {fp_detected}")
        print(f"  Recall         : {recall:.1%}")
        print(f"  Precision      : {precision:.1%}")
        print(f"{'='*60}")

        assert recall    >= RECALL_TARGET,    f"Recall {recall:.1%} < {RECALL_TARGET:.0%}"
        assert precision >= PRECISION_TARGET, f"Precision {precision:.1%} < {PRECISION_TARGET:.0%}"
