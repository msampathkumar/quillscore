"""Built-in checks and the default registry.

Phase 1 ships the deterministic, offline core. `default_registry()` wires the
checks that run with no network and no model. proselint and Vale-backed checks
join here as they land.
"""

from __future__ import annotations

from quillscore.checks.deterministic.readability import ReadabilityCheck
from quillscore.checks.deterministic.slop_rules import SlopRulesCheck
from quillscore.checks.deterministic.structure import StructureCheck
from quillscore.registry import CheckRegistry


def default_registry() -> CheckRegistry:
    """Return a registry populated with the built-in deterministic checks."""
    registry = CheckRegistry()
    for check in (ReadabilityCheck(), StructureCheck(), SlopRulesCheck()):
        registry.register(check)
    return registry
