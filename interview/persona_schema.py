"""Concrete JSON schemas for persona interview tools.

Field names and enum values follow the core CLI templates and validators in
``persona/core``. Only the JSON Schema subset implemented by
``interview.validation`` is used.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_PERSONA_ROOT = _REPO_ROOT / "persona"
if str(_PERSONA_ROOT) not in sys.path:
    sys.path.insert(0, str(_PERSONA_ROOT))

from core import adjustments, blind, evidence, predictions, situations, viability  # noqa: E402
from core.config import list_profiles  # noqa: E402
from core.predictions import MAIN_AGENT  # noqa: E402
from core.situations import DIRECTIONS, STATES  # noqa: E402
from interview.validation import tool_definition  # noqa: E402

PROFILES = list_profiles()

_NONEMPTY_PATTERN = r"^[^\n\r]+$"
_SKILL_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
_QUESTION_PATTERN = r"^[\s\S]*\?\s*$"

_BLIND_ACTIONS = {
    "answer": "Record the person's verbatim answers for held-out case IDs after both predictions exist.",
    "case": "Add a fresh held-out case from a worker who wrote none of its predictions.",
    "diagnose": "Record an independent diagnosis of scored misses for the current blind run.",
    "judge": "Judge a held-out case's paired predictions against the person's answer.",
    "predict": "Record one predictor arm's prediction for a held-out case.",
    "resume": "Record a person-authorized retry after the failed-run limit on the current run.",
    "show": "Show blind-test results, cases, baseline comparison, improvements and regressions.",
    "start": "Start a blind-test run from the current compile and settled replay cases.",
}


def _text(description: str | None = None, **extra: Any) -> dict[str, Any]:
    schema: dict[str, Any] = {"type": "string", "minLength": 1}
    if description:
        schema["description"] = description
    schema.update(extra)
    return schema


def _profile(*, nullable: bool = False, description: str | None = None) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": ["string", "null"] if nullable else "string",
        "enum": ([None, *PROFILES] if nullable else list(PROFILES)),
    }
    if description:
        schema["description"] = description
    return schema


def _object(
    properties: dict[str, Any],
    required: list[str] | tuple[str, ...] = (),
    *,
    description: str | None = None,
    closed: bool = True,
) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": not closed,
    }
    if description:
        schema["description"] = description
    return schema


def _template_fields(
    template: dict[str, Any], schemas: dict[str, Any], *extra: str
) -> dict[str, Any]:
    names = [*template, *(name for name in extra if name not in template)]
    unknown = [name for name in names if name not in schemas]
    unused = sorted(set(schemas) - set(names))
    if unknown or unused:
        detail = []
        if unknown:
            detail.append(f"missing schemas for template fields: {', '.join(unknown)}")
        if unused:
            detail.append(f"unused field schemas: {', '.join(unused)}")
        raise ValueError("; ".join(detail))
    return {name: schemas[name] for name in names}


def _record_or_list(record: dict[str, Any], description: str) -> dict[str, Any]:
    return {
        "description": description,
        "oneOf": [
            record,
            {"type": "array", "items": record},
        ],
    }


def _tool(
    description: str,
    properties: dict[str, Any],
    required: list[str] | tuple[str, ...] = (),
    **extra: Any,
) -> dict[str, Any]:
    definition = tool_definition(description, properties, list(required))
    for key, value in extra.items():
        definition["inputSchema"][key] = value
    return definition


def _action_tool(description: str, actions: dict[str, dict[str, Any]]) -> dict[str, Any]:
    branches: list[dict[str, Any]] = []
    for action, spec in actions.items():
        properties = {
            "action": {"type": "string", "const": action},
            **spec["properties"],
        }
        branch: dict[str, Any] = {
            "type": "object",
            "title": action,
            "description": spec.get("description", f"Perform `{action}`."),
            "properties": properties,
            "required": ["action", *spec.get("required", [])],
            "additionalProperties": False,
        }
        for key in ("anyOf", "oneOf", "allOf"):
            if key in spec:
                branch[key] = spec[key]
        branches.append(branch)

    merged: dict[str, dict[str, Any]] = {}
    seen: dict[str, list[dict[str, Any]]] = {}
    for branch in branches:
        for name, schema in branch["properties"].items():
            if name == "action":
                continue
            options = seen.setdefault(name, [])
            if schema not in options:
                options.append(schema)
    for name, options in seen.items():
        if len(options) == 1:
            merged[name] = options[0]
        else:
            merged[name] = {
                "description": f"Action-specific `{name}`; see the oneOf branches.",
                "anyOf": options,
            }
    root_properties = {
        "action": {
            "type": "string",
            "enum": list(actions),
            "description": "Action to perform.",
        },
        **merged,
    }
    return _tool(description, root_properties, ["action"], oneOf=branches)


_EVIDENCE_RECORD = _object(
    _template_fields(
        evidence.template(),
        {
            "profile": _profile(
                nullable=True,
                description="Optional registered profile, or null for shared evidence.",
            ),
            "claim": _text(
                "Non-empty single-line claim, at most 300 characters.",
                maxLength=300,
                pattern=_NONEMPTY_PATTERN,
            ),
            "source": _text(
                "Local file path with optional :START or :START-END, or an external locator such as a URL or session id.",
            ),
            "quote": _text("Verbatim quote checked against local sources on add."),
            "author": _text("Required author for new evidence records."),
            "model": _text("Optional model name."),
            "supersedes": _text("Optional current evidence id this record replaces."),
        },
        "supersedes",
    ),
    ["claim", "source", "quote", "author"],
    description=(
        "Evidence record with the fields shown by `python -m core evidence template` "
        f"({', '.join(evidence.template())}) plus optional `supersedes`."
    ),
)

_SITUATION_DIRECTION = _object(
    {
        "findings": {
            "type": "string",
            "description": "Findings for this direction; non-empty when status is found or none found.",
        },
        "evidence": {
            "type": "array",
            "items": _text("Current evidence id cited by this direction."),
            "description": "Current evidence ids; may be empty on an ungraded draft.",
        },
        "status": {
            "type": "string",
            "enum": ["found", "none found", "needs research"],
            "description": "Semantic compass status.",
        },
    },
    ["findings", "evidence", "status"],
    description="One compass direction with findings, current evidence ids and status.",
)

_SITUATION_COMPASS = _object(
    {direction: _SITUATION_DIRECTION for direction in DIRECTIONS},
    list(DIRECTIONS),
    description="Four-direction compass keyed by north, west, east and south.",
)

_SITUATION_RECORD = _object(
    _template_fields(
        situations.template(),
        {
            "profile": _profile(description="Registered profile this situation belongs to."),
            "summary": _text("Short situation summary."),
            "translation": _text("How this situation should be read."),
            "compass": _SITUATION_COMPASS,
            "grade": {
                "type": "integer",
                "minimum": 0,
                "maximum": 3,
                "description": "Evidence grade from 0 to 3 authored by the compass-compile worker.",
            },
            "grade_reason": _text(
                "Why the grade applies; 'pending compilation' is reserved for ungraded drafts."
            ),
            "reason": _text("Why this situation matters."),
            "model": _text("Authoring model name."),
            "categories": {
                "type": "array",
                "minItems": 1,
                "items": _text("Questionnaire category for this profile."),
                "description": "At least one seed category of the profile.",
            },
            "hypothetical": _text(
                "Question testing how the person would approach this situation; required unless set_aside is set."
            ),
            "set_aside": _text("Verifier reason for setting this situation aside."),
            "author": _text("Author id; a graded or set-aside verifier must be independent."),
            "skills": {
                "type": "array",
                "items": _text(
                    "Lowercase hyphenated skill slug.", pattern=_SKILL_PATTERN
                ),
                "description": "Optional related skill slugs.",
            },
            "supersedes": _text("Optional current situation id this record replaces."),
        },
        "skills",
        "set_aside",
        "supersedes",
    ),
    [
        "profile",
        "summary",
        "translation",
        "compass",
        "grade",
        "grade_reason",
        "reason",
        "model",
        "categories",
        "author",
    ],
    description=(
        "Situation record with the fields shown by `python -m core situation template` "
        f"({', '.join(situations.template())}) plus new-record fields validated by core.situations."
    ),
)
_SITUATION_RECORD["anyOf"] = [
    {"required": ["hypothetical"]},
    {"required": ["set_aside"]},
]

_PREDICTION_RECORD = _object(
    _template_fields(
        predictions.template(),
        {
            "profile": _profile(
                nullable=True,
                description="Optional registered profile; null takes the situation profile.",
            ),
            "situation": _text("Current situation id or root this prediction targets."),
            "prediction": _text("Predictor's stated prediction, recorded before the person's answer."),
            "author": _text("Predictor subagent author id; not the main agent."),
            "model": {
                "type": "string",
                "description": "Optional model name; an empty string is treated as absent.",
            },
        },
    ),
    ["situation", "prediction", "author"],
    description=(
        "Prediction record with the fields shown by `python -m core prediction template` "
        f"({', '.join(predictions.template())}); the CLI assigns id, created_at and notes_lines."
    ),
)

_VIABILITY_RECORD = _object(
    _template_fields(
        viability.template(),
        {
            "profile": _profile(description="Registered profile being reviewed."),
            "verdict": {"type": "string", "enum": list(viability.VERDICTS)},
            "reason": _text("Why the verdict applies and what decision it changes."),
            "gaps": {
                "type": "array",
                "items": _text("Question ending in '?' and the decision it changes."),
                "description": "Required for not_yet: exactly one targeted question.",
            },
            "author": _text("Independent verifier author id; not the main agent or a producer."),
            "model": {"type": "string", "description": "Optional model name."},
        },
    ),
    ["profile", "verdict", "reason", "author"],
    description=(
        "Viability record with the fields shown by `python -m core viability template` "
        f"({', '.join(viability.template())}); not_yet requires exactly one gap question ending in '?'."
    ),
)
_VIABILITY_RECORD["oneOf"] = [
    {"properties": {"verdict": {"const": "viable"}}},
    {
        "properties": {
            "verdict": {"const": "not_yet"},
            "gaps": {
                "minItems": 1,
                "maxItems": 1,
                "items": {"pattern": _QUESTION_PATTERN},
            },
        },
        "required": ["gaps"],
    },
]

_BLIND_CASE_RECORD = _object(
    {
        "profile": _profile(description="Registered profile for the held-out case."),
        "hypothetical": _text("Fresh held-out question not already in notes or earlier cases."),
        "categories": {
            "type": "array",
            "minItems": 1,
            "items": _text("Questionnaire category of the profile."),
        },
        "author": _text("Held-out case author id; not the main agent."),
    },
    ["profile", "hypothetical", "categories", "author"],
    description="Held-out case record (`python -m core blind case`).",
)

_BLIND_PREDICTION_RECORD = _object(
    {
        "case": _text("Held-out case id from the current blind run."),
        "arm": {"type": "string", "enum": list(blind.ARMS)},
        "prediction": _text("That arm's prediction of the person's answer."),
        "author": _text("Predictor id; one independent predictor per arm."),
    },
    ["case", "arm", "prediction", "author"],
    description="Blind arm prediction record (`python -m core blind predict`).",
)

_BLIND_JUDGMENT_RECORD = _object(
    {
        "case": _text("Held-out case id from the current blind run."),
        "first": {"type": "string", "enum": list(blind.VERDICTS)},
        "second": {"type": "string", "enum": list(blind.VERDICTS)},
        "reason": _text("Why each paired prediction matched or missed."),
        "author": _text("Independent judge id; cannot be a case or prediction author."),
    },
    ["case", "first", "second", "reason", "author"],
    description="Blinded judgment record (`python -m core blind judge`).",
)

_BLIND_DIAGNOSIS_RECORD = _object(
    {
        "profile": _profile(description="Registered profile whose run missed."),
        "run": _text("Current blind run id with undiagnosed misses."),
        "action": {
            "type": "string",
            "enum": ["recompile", "interview", "review"],
            "description": "Chosen follow-up for the misses.",
        },
        "reason": _text("Why the chosen follow-up addresses the misses."),
        "author": _text("Independent reviewer id; not a case, predictor or judge author."),
    },
    ["profile", "run", "action", "reason", "author"],
    description="Blind miss diagnosis record (`python -m core blind diagnose`).",
)

_BLIND_RESUME_RECORD = _object(
    {
        "profile": _profile(description="Registered profile whose current run hit the retry limit."),
        "reason": _text("The person's decision and reason for retrying."),
        "author": _text("The person who decided; not the main agent."),
    },
    ["profile", "reason", "author"],
    description="Person-authorized blind retry record (`python -m core blind resume`).",
)

_ADJUSTMENT_COMMON = {
    "profile": _profile(description="Registered profile whose run missed."),
    "run": _text("Current blind run id diagnosed for recompile."),
    "cases": {
        "type": "array",
        "minItems": 1,
        "items": _text("Missed case id covered exactly once by the batch."),
    },
    "author": _text("Independent author id; not the main agent, diagnosis or blind authors."),
    "evidence": {
        "type": "array",
        "minItems": 1,
        "items": _text("Current evidence id for this profile."),
    },
    "supersedes": _text("Optional active adjustment id to replace or retire."),
}
_ADJUSTMENT_COMMON_REQUIRED = ["profile", "run", "cases", "author", "evidence"]
_RULE_FIELDS = {
    "target": {
        "type": "string",
        "enum": list(adjustments.TARGETS),
        "description": "Artifact target this rule corrects.",
    },
    "rule": _text("Generalized rule that corrects the missed cases."),
    "when": _text("Condition under which the rule applies."),
    "unless": _text("Exception or boundary limiting the rule."),
    "cause": _text("Why the current compiled output missed this."),
}
_ADJUSTMENT_RULE_RECORD = _object(
    {
        **_ADJUSTMENT_COMMON,
        **_RULE_FIELDS,
    },
    [*_ADJUSTMENT_COMMON_REQUIRED, *adjustments.RULE_FIELDS],
    description="Active correction rule; one of the adjustment record variants.",
)
_ADJUSTMENT_RETIRE_RECORD = _object(
    {
        **_ADJUSTMENT_COMMON,
        "retire": {"type": "boolean", "const": True},
        "reason": _text("Why the active adjustment is retired."),
    },
    [*_ADJUSTMENT_COMMON_REQUIRED, "supersedes", "retire", "reason"],
    description="Retirement record; includes common provenance fields, supersedes, retire=true and reason.",
)
_ADJUSTMENT_RECORD = {
    "description": "One adjustment rule or retirement record.",
    "oneOf": [_ADJUSTMENT_RULE_RECORD, _ADJUSTMENT_RETIRE_RECORD],
}
_ADJUSTMENT_BATCH = {
    "description": "One adjustment record or a non-empty atomic batch covering all missed cases.",
    "oneOf": [
        _ADJUSTMENT_RECORD,
        {"type": "array", "minItems": 1, "items": _ADJUSTMENT_RECORD},
    ],
}

_ADJUSTMENT_CHECK = _object(
    {
        "id": _text("Active adjustment id covered by this check."),
        "path": _text("Target artifact path relative to $CA_HOME."),
        "quote": _text("Exact excerpt in the cited artifact expressing the rule."),
        "reason": _text("Why the excerpt covers the adjustment."),
    },
    ["id", "path", "quote", "reason"],
)
_ADJUSTMENT_REVIEW_CHECKS = _object(
    {
        "profile": _profile(description="Registered profile being reviewed."),
        "author": _text("Independent reviewer id; not the main agent or adjustment author."),
        "snapshot": _text("Current adjustment fingerprint and artifact digest snapshot."),
        "checks": {
            "type": "array",
            "minItems": 1,
            "items": _ADJUSTMENT_CHECK,
        },
    },
    ["profile", "author", "snapshot", "checks"],
    description="Coverage review verifying every active adjustment in its target artifact.",
)
_ADJUSTMENT_REVIEW_PROBLEM = _object(
    {
        "profile": _profile(description="Registered profile being reviewed."),
        "author": _text("Independent reviewer id; not the main agent or adjustment author."),
        "snapshot": _text("Current adjustment fingerprint and artifact digest snapshot."),
        "problem": _text("Unresolved coverage problem instead of checks."),
    },
    ["profile", "author", "snapshot", "problem"],
    description="Problem report that pauses for human review instead of coverage checks.",
)
_ADJUSTMENT_REVIEW = {
    "description": "Independent adjustment coverage review: either checks or a problem report.",
    "oneOf": [_ADJUSTMENT_REVIEW_CHECKS, _ADJUSTMENT_REVIEW_PROBLEM],
}

_ANSWER_MAP = {
    "type": "object",
    "minProperties": 1,
    "additionalProperties": _text("Verbatim answer for the held-out case."),
    "description": "Object mapping held-out case IDs to the person's verbatim answers.",
}


def tools() -> dict[str, dict[str, Any]]:
    """Return concrete tool definitions for every persona operation except persona_worker."""
    return {
        "persona_state": _tool(
            "Read persona interview state: process gates, per-profile ledgers, open situations, "
            "compile and blind status, pending notes, override and read-only finish summary.",
            {"profile": _profile(description="Optional registered profile to filter.")},
        ),
        "persona_seeds": _tool(
            "List questionnaire seed categories and prompts for a profile as background material, not a script.",
            {"profile": _profile(description="Registered profile.")},
            ["profile"],
        ),
        "persona_answer": _tool(
            "Append the person's verbatim interview answer with a tentative reading to shared notes; "
            "optionally name situation roots it tests. Refuses when a linked root has an unchecked "
            "issued predictor unless without_prediction is true.",
            {
                "question": _text("The question asked."),
                "answer": _text("The person's words verbatim."),
                "reading": _text("Tentative reading of the answer."),
                "title": _text("Optional notes entry title.", default="Interview answer"),
                "roots": {
                    "type": "array",
                    "items": _text("Situation id or root tested by the question."),
                    "default": [],
                },
                "without_prediction": {
                    "type": "boolean",
                    "default": False,
                    "description": "Append even though a predictor returned without recording.",
                },
            },
            ["question", "answer", "reading"],
        ),
        "persona_followup": _tool(
            "Append a follow-up question and verbatim answer to the last unfiled and uncompared interview notes entry.",
            {
                "question": _text("The follow-up question."),
                "answer": _text("The person's words verbatim."),
                "reading": _text("Tentative reading of the answer."),
            },
            ["question", "answer", "reading"],
        ),
        "persona_skip": _tool(
            "Mark an interview notes entry as holding no evidence, with a reason.",
            {
                "source": _text("Notes source range NOTES:START-END."),
                "reason": _text("Why the entry holds no evidence."),
            },
            ["source", "reason"],
        ),
        "persona_evidence": _action_tool(
            "Add quote-checked evidence records, list current evidence, or re-check quotes against "
            "their sources. `add` accepts one evidence record (same fields as `python -m core evidence "
            "template`, plus optional supersedes) or an array of records.",
            {
                "add": {
                    "description": "Add one evidence record or a batch; each quote is verified and new records require author.",
                    "properties": {
                        "records": _record_or_list(
                            _EVIDENCE_RECORD,
                            "One evidence record or an array of evidence records.",
                        ),
                    },
                    "required": ["records"],
                },
                "list": {
                    "description": "List current evidence, optionally filtered by profile or unlinked evidence.",
                    "properties": {
                        "profile": _profile(description="Optional registered profile filter."),
                        "unlinked": {
                            "type": "boolean",
                            "description": "Only evidence not cited by any current situation.",
                        },
                    },
                },
                "check": {
                    "description": "Re-verify current evidence quotes read-only; corrections require a superseding add.",
                    "properties": {
                        "ids": {
                            "type": "array",
                            "items": _text("Current evidence id to re-check."),
                            "description": "Optional subset; omit to check all current evidence.",
                        },
                    },
                },
            },
        ),
        "persona_situation": _action_tool(
            "Add a compass-graded situation record, list current situations with state, or show one "
            "current situation with expanded evidence. `add` takes a record shaped like `python -m core "
            "situation template` with required new-record fields.",
            {
                "add": {
                    "description": "Validate and add one situation record, enforcing evidence links, supersedes and verifier rules.",
                    "properties": {"record": _SITUATION_RECORD},
                    "required": ["record"],
                },
                "list": {
                    "description": "List current situations with computed state, optionally filtered.",
                    "properties": {
                        "profile": _profile(description="Optional registered profile filter."),
                        "state": {"type": "string", "enum": list(STATES)},
                        "min_grade": {"type": "integer", "minimum": 0, "maximum": 3},
                    },
                },
                "show": {
                    "description": "Show the current record for a situation id or root with expanded evidence.",
                    "properties": {"id": _text("Situation id or root.")},
                    "required": ["id"],
                },
            },
        ),
        "persona_prediction": _action_tool(
            "Record an independent prediction of the person's answer, check it against an answer entry, "
            "or list predictions. `add` takes a record shaped like `python -m core prediction template`.",
            {
                "add": {
                    "description": "Record a predictor subagent's prediction for an open situation.",
                    "properties": {"record": _PREDICTION_RECORD},
                    "required": ["record"],
                },
                "check": {
                    "description": "Compare one unchecked prediction with the person's answer entry.",
                    "properties": {
                        "id": _text("Prediction id to check."),
                        "source": {
                            "type": ["string", "null"],
                            "description": "Notes source range NOTES:START-END; required for matched or missed, null only for void with no answer entry.",
                        },
                        "verdict": {"type": "string", "enum": list(predictions.VERDICTS)},
                        "learning": _text("What the answer taught."),
                        "author": _text(
                            "Comparing subagent author id; must differ from the predictor.",
                            default=MAIN_AGENT,
                        ),
                    },
                    "required": ["id", "verdict", "learning"],
                },
                "list": {
                    "description": "List predictions with their checks, optionally for one profile.",
                    "properties": {
                        "profile": _profile(description="Optional registered profile filter."),
                    },
                },
            },
        ),
        "persona_viability": _action_tool(
            "Record an independent viability verdict or show the current viability status for a profile. "
            "`add` takes a record shaped like `python -m core viability template`.",
            {
                "add": {
                    "description": "Record a verifier subagent's viable or not_yet verdict; not_yet needs one gap question ending in '?'.",
                    "properties": {"record": _VIABILITY_RECORD},
                    "required": ["record"],
                },
                "show": {
                    "description": "Show viability status, input fingerprint, current verdict and latest verdict.",
                    "properties": {
                        "profile": _profile(description="Registered profile."),
                    },
                    "required": ["profile"],
                },
            },
        ),
        "persona_compile": _action_tool(
            "Prepare a compile run from a current viable verdict, synthesize candidates into a profile "
            "prompt, or stamp built alignment artifacts.",
            {
                "prepare": {
                    "description": "Prepare a compile run and draft prompt for a profile.",
                    "properties": {
                        "profile": _profile(description="Registered profile."),
                    },
                    "required": ["profile"],
                },
                "synthesize": {
                    "description": "Synthesize a profile prompt from a compile run's finished candidates.",
                    "properties": {
                        "profile": _profile(description="Registered profile."),
                        "run_id": _text("Optional compile run id; defaults to the active run."),
                    },
                    "required": ["profile"],
                },
                "stamp": {
                    "description": "Stamp built alignment artifacts with the current compile stamp.",
                    "properties": {},
                },
            },
        ),
        "persona_draft": _action_tool(
            "Prepare private draft prompts without changing active compilation, or save your synthesis "
            "as an unvalidated SOUL draft under CA_HOME. Action soul requires content.",
            {
                "prompt": {
                    "description": "Write private draft prompts from current ledgers for one or all profiles.",
                    "properties": {
                        "profile": _profile(description="Optional registered profile; omit for all profiles."),
                    },
                },
                "soul": {
                    "description": "Write an unvalidated SOUL draft under CA_HOME only; never writes the live prompts repository.",
                    "properties": {
                        "profile": _profile(description="Optional registered profile context."),
                        "content": _text("Your synthesized unvalidated SOUL draft content."),
                    },
                    "required": ["content"],
                },
            },
        ),
        "persona_blind": _action_tool(
            "Run the blinded predictive comparison against the control baseline: start, show results, "
            "add cases or predictions, judge, record held-out answers, diagnose misses, or record a "
            "person-authorized resume.",
            {
                "start": {
                    "description": _BLIND_ACTIONS["start"],
                    "properties": {"profile": _profile(description="Registered profile.")},
                    "required": ["profile"],
                },
                "show": {
                    "description": _BLIND_ACTIONS["show"],
                    "properties": {"profile": _profile(description="Registered profile.")},
                    "required": ["profile"],
                },
                "case": {
                    "description": _BLIND_ACTIONS["case"],
                    "properties": {"record": _BLIND_CASE_RECORD},
                    "required": ["record"],
                },
                "predict": {
                    "description": _BLIND_ACTIONS["predict"],
                    "properties": {"record": _BLIND_PREDICTION_RECORD},
                    "required": ["record"],
                },
                "judge": {
                    "description": _BLIND_ACTIONS["judge"],
                    "properties": {"record": _BLIND_JUDGMENT_RECORD},
                    "required": ["record"],
                },
                "diagnose": {
                    "description": _BLIND_ACTIONS["diagnose"],
                    "properties": {"record": _BLIND_DIAGNOSIS_RECORD},
                    "required": ["record"],
                },
                "answer": {
                    "description": _BLIND_ACTIONS["answer"],
                    "properties": {"answers": _ANSWER_MAP},
                    "required": ["answers"],
                },
                "resume": {
                    "description": _BLIND_ACTIONS["resume"],
                    "properties": {
                        "record": _BLIND_RESUME_RECORD,
                        "profile": _profile(description="Registered profile; use with reason and author when record is omitted."),
                        "reason": _text("The person's decision and reason for retrying."),
                        "author": _text("The person who decided; not the main agent."),
                    },
                    "anyOf": [
                        {"required": ["record"]},
                        {"required": ["profile", "reason", "author"]},
                    ],
                },
            },
        ),
        "persona_adjustment": _action_tool(
            "Record independent representation adjustments, review their coverage in built artifacts, "
            "or list active adjustments for a profile.",
            {
                "add": {
                    "description": "Record one adjustment rule/retirement or a non-empty atomic batch covering every missed case once.",
                    "properties": {
                        "batch": _ADJUSTMENT_BATCH,
                        "record": _ADJUSTMENT_BATCH,
                    },
                    "anyOf": [
                        {"required": ["batch"]},
                        {"required": ["record"]},
                    ],
                },
                "review": {
                    "description": "Record an independent coverage review or problem report for the current adjustment snapshot.",
                    "properties": {
                        "review": _ADJUSTMENT_REVIEW,
                        "record": _ADJUSTMENT_REVIEW,
                    },
                    "anyOf": [
                        {"required": ["review"]},
                        {"required": ["record"]},
                    ],
                },
                "list": {
                    "description": "List active adjustments and rendered rules for a profile.",
                    "properties": {
                        "profile": _profile(description="Registered profile."),
                    },
                    "required": ["profile"],
                },
            },
        ),
        "persona_override": _tool(
            "Record the person's explicit override decision with its reason in a separate ledger; "
            "the validation verdict is preserved unchanged. Scope validation accepts a private draft "
            "only; scope build accepts the exact built SOUL and skills.",
            {
                "reason": _text("The person's reason for the override."),
                "author": _text("Name or author id of the person making the decision."),
                "human": _text("Alias for author when author is omitted."),
                "profile": _profile(description="Optional registered profile the override concerns."),
                "scope": {
                    "type": "string",
                    "enum": ["validation", "build"],
                    "default": "validation",
                    "description": "Default validation accepts a private draft only. Use build only for explicit acceptance of the exact built SOUL and skills.",
                },
                "decision": _text("Override decision.", default="accept"),
                "note": _text("Optional note from the person."),
            },
            ["reason"],
            anyOf=[{"required": ["author"]}, {"required": ["human"]}],
        ),
        "persona_finish": _tool(
            "Return a read-only finish summary within the bounded question budget: outcome, validation "
            "status, override, artifacts, notes entries and remaining gaps. It writes no separate finish "
            "ledger and never writes the live prompts repository.",
            {
                "reason": _text("Optional reason for finishing."),
                "outcome": {
                    "type": "string",
                    "enum": ["draft", "blocked"],
                    "description": "Requested outcome when validation has not passed and no override applies.",
                },
            },
        ),
        "persona_publish": _tool(
            "Publish built SOUL and skills to the prompts repository with the existing hand-edit "
            "safeguard; requires passing validation or a separately recorded build override.",
            {},
        ),
    }


__all__ = ["tools"]
