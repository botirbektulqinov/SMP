"""Minimal Python code runner for coding challenges."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from app.schemas.coding import CodingCaseResultRead

EXECUTION_TIMEOUT_SECONDS = 3


def _summarize_stderr(stderr: str) -> str:
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    if not lines:
        return "Code execution failed."

    summary = lines[-1]
    for line in reversed(lines):
        match = re.search(r'File "<string>", line (\d+)', line)
        if match:
            return f"Line {match.group(1)}: {summary}"
    return summary


def _build_harness(*, function_name: str, code: str, test_cases: list[dict]) -> str:
    payload = json.dumps(test_cases)
    return f"""
import json
import inspect

student_globals = {{}}
student_locals = {{}}
code = {code!r}
exec(code, student_globals, student_locals)
target = student_locals.get({function_name!r}) or student_globals.get({function_name!r})
if target is None:
    raise RuntimeError("Function '{function_name}' was not defined.")

signature = inspect.signature(target)

def parse_jsonish(raw):
    if not isinstance(raw, str):
        return raw
    text = raw.strip()
    if not text:
        return text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text

def normalize(value):
    if isinstance(value, tuple):
        value = list(value)
    if isinstance(value, set):
        value = sorted(value)
    if isinstance(value, (dict, list, int, float, bool)) or value is None:
        return json.dumps(value, ensure_ascii=True, sort_keys=True)
    return str(value).strip()

def invoke_target(parsed_input):
    parameters = list(signature.parameters.values())
    positional_params = [
        parameter
        for parameter in parameters
        if parameter.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    required_positional = [
        parameter
        for parameter in positional_params
        if parameter.default is inspect.Parameter.empty
    ]
    has_varargs = any(parameter.kind == inspect.Parameter.VAR_POSITIONAL for parameter in parameters)
    has_varkw = any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters)

    if isinstance(parsed_input, dict) and ("args" in parsed_input or "kwargs" in parsed_input):
        args = parsed_input.get("args", [])
        kwargs = parsed_input.get("kwargs", {{}})
        if not isinstance(args, list):
            args = [args]
        if not isinstance(kwargs, dict):
            raise RuntimeError("kwargs must be a JSON object.")
        return target(*args, **kwargs)

    if parsed_input is None and not required_positional:
        return target()

    if isinstance(parsed_input, list):
        if len(positional_params) == 1 and not has_varargs:
            return target(parsed_input)
        if len(required_positional) > 1 or has_varargs:
            return target(*parsed_input)
        return target(parsed_input)

    if isinstance(parsed_input, dict):
        if not positional_params and has_varkw:
            return target(**parsed_input)
        return target(parsed_input)

    return target(parsed_input)

results = []
for case in json.loads({payload!r}):
    raw_input = case["input"]
    parsed_input = parse_jsonish(raw_input)

    try:
        output = invoke_target(parsed_input)
        actual_output = normalize(output)
        expected_output = normalize(parse_jsonish(case["expected_output"]))
        passed = actual_output == expected_output
        results.append({{
            "input": raw_input,
            "expected_output": case["expected_output"],
            "actual_output": actual_output,
            "passed": passed,
            "error": None,
            "is_hidden": case.get("is_hidden", False),
        }})
    except Exception as exc:
        results.append({{
            "input": raw_input,
            "expected_output": case["expected_output"],
            "actual_output": None,
            "passed": False,
            "error": str(exc),
            "is_hidden": case.get("is_hidden", False),
        }})

print(json.dumps(results))
"""


def evaluate_python_submission(*, function_name: str, code: str, test_cases: list[dict]) -> list[CodingCaseResultRead]:
    """Execute Python code against challenge test cases."""
    harness = _build_harness(function_name=function_name, code=code, test_cases=test_cases)
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp_file:
        tmp_file.write(harness)
        tmp_path = Path(tmp_file.name)

    try:
        completed = subprocess.run(
            [sys.executable, "-I", str(tmp_path)],
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return [
            CodingCaseResultRead(
                input=case["input"],
                expected_output=case["expected_output"],
                actual_output=None,
                passed=False,
                error=f"Execution timed out after {EXECUTION_TIMEOUT_SECONDS} seconds.",
                is_hidden=case.get("is_hidden", False),
            )
            for case in test_cases
        ]
    finally:
        tmp_path.unlink(missing_ok=True)

    if completed.returncode != 0:
        stderr = _summarize_stderr(completed.stderr)
        return [
            CodingCaseResultRead(
                input=case["input"],
                expected_output=case["expected_output"],
                actual_output=None,
                passed=False,
                error=stderr,
                is_hidden=case.get("is_hidden", False),
            )
            for case in test_cases
        ]

    return [CodingCaseResultRead.model_validate(item) for item in json.loads(completed.stdout or "[]")]
