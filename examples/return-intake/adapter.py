"""Planner, code editor, and verification commands for the isolated tutorial."""

import json
from pathlib import Path
import re
import subprocess
import sys

COCKPIT = Path(__file__).resolve().parents[2]
EDITABLE = ("receipts.py", "matching.py")
TEST_FILES = (*EDITABLE, "test_returns.py", "scenario.py")
CASES = {
    "existing-return": "ReceiveTests.test_existing_registered_return",
    "receive-first": "ReceiveTests.test_unregistered_return_can_be_received",
    "repeat-scan": "ReceiveTests.test_a_second_scan_keeps_first_receipt",
    "keep-original-receipt": "MatchTests.test_match_preserves_original_receipt",
    "repeat-association": "MatchTests.test_same_match_is_idempotent",
    "reject-wrong-request": "MatchTests.test_unknown_receipt_or_wrong_request_is_rejected",
    "reject-overwrite": "MatchTests.test_a_second_request_cannot_replace_the_first",
    "keep-existing-association": "MatchTests.test_pre_registered_association_cannot_be_overwritten",
    "parcel-to-request-flow": "FlowTests.test_parcel_first_then_request",
}


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, encoding="utf-8").strip()


def copilot_args(executable: str, prompt: str) -> list[str]:
    return [executable, "--prompt", prompt, "--disable-builtin-mcps", "--no-custom-instructions",
            "--no-auto-update", "--no-ask-user", "--no-color"]


def run_planner(executable: str, request: dict) -> dict:
    phase = request["phase"]
    context = {key: request.get(key) for key in ("requirement", "answers", "outline", "design")}

    def ask(instruction: str) -> str:
        prompt = ("你是本地 Git 项目的需求规划助手。只写规划，不调用工具，不修改任何文件。"
                  "\n" + instruction + "\n\n本轮输入：\n" + json.dumps(context, ensure_ascii=False))
        process = subprocess.run([*copilot_args(executable, prompt), "--silent",
                                  "--deny-tool=shell", "--deny-tool=write"],
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 encoding="utf-8", timeout=145, check=True)
        text = process.stdout.strip()
        if not text:
            raise ValueError(f"The planner returned an empty {phase}")
        return text

    if phase == "outline":
        return {"content": ask("用 5 行以内的中文总结已确认的业务规则。说明旧流程、本轮改动和验收条件，"
                               "准确保留原收件记录的约束。")}

    if phase == "design":
        return {"content": ask("业务规则已确认。练习项目的两个业务模块都是本地 Python 代码。"
                               "收件只改 receipts.py 的 receive 函数，允许申请号为空并保留重复扫描逻辑。"
                               "后补关联只改 matching.py 的 associate 函数，用现有 links 字典另存关系，原收件记录保持原样。"
                               "基于已有的 test_returns.py 验证正常收件、重复操作、错配和旧流程。"
                               "用四行中文分别交代收件、关联、依赖和验证，明确写出两个业务文件名。")}

    # The model supplies the implementation notes. The training project fixes file ownership
    # and the dependency so its two independent verification commands stay reproducible.
    tasks = ask("只给出两行任务说明，不要 JSON 和代码块。第一行以 RECEIVE: 开头，"
                "要求只改 receipts.py 的 receive 函数，允许未知申请时建立申请号为空的记录，保留旧行为与首次记录。"
                "第二行以 MATCH: 开头，要求只改 matching.py 的 associate 函数，验证申请对应包裹、保留原记录、"
                "用 links 另存关联，允许同一关联重试并拒绝覆盖已有匹配。两项都保持函数签名与现有测试不变。")
    descriptions = dict(re.findall(r"(?m)^(RECEIVE|MATCH):[ \t]*(.+)$", tasks))
    if descriptions.keys() != {"RECEIVE", "MATCH"}:
        raise ValueError("Expected one RECEIVE: line and one MATCH: line from the planner")
    return {"plan": {"schema": 2, "slices": [
        {"id": "receive-first", "task": descriptions["RECEIVE"], "targets": [
            {"repository": "app", "scopes": ["receipts.py"]}]},
        {"id": "link-request", "task": descriptions["MATCH"], "needs": ["receive-first"], "targets": [
            {"repository": "app", "scopes": ["matching.py"]}]},
    ]}}


def run_editor(executable: str, task: str) -> int:
    args = copilot_args(executable, task + "\n读取现有测试以核对验收条件。只修改任务允许的文件，不执行 Git 操作。")
    return subprocess.call([*args, "--available-tools=view,apply_patch,edit,str_replace_editor,create",
                            "--allow-tool=write", "--deny-tool=shell"], stdin=subprocess.DEVNULL)


def verify_slice() -> int:
    changed = git("diff", "HEAD", "--name-only").splitlines()
    tests = {
        "receipts.py": ["test_returns.ReceiveTests"],
        "matching.py": ["test_returns.MatchTests", "test_returns.FlowTests"],
    }
    if len(changed) != 1 or changed[0] not in tests:
        raise ValueError(f"Unexpected slice changes: {changed}")
    return subprocess.call([sys.executable, "-B", "-m", "unittest", "-v", *tests[changed[0]]])


def verify_files(directory: Path, expected: dict[str, bytes]) -> None:
    for name, content in expected.items():
        path = directory / name
        if not path.is_file() or path.read_bytes() != content:
            raise ValueError(f"{name} does not match the approved candidate")


def check_candidate(request: dict, state: Path, staging: Path) -> dict:
    phase = request["phase"]
    iteration = request["identity"]["iteration"]
    status = json.loads(subprocess.check_output([
        sys.executable, "-B", "-m", "delivery_orchestrator", "--state-dir", str(state), "status", iteration,
    ], cwd=COCKPIT, encoding="utf-8"))
    candidate = Path(status["candidates"]["app"]["workspace"])
    head = git("rev-parse", "HEAD", cwd=candidate)
    if request["versions"] != {"app": head}:
        raise ValueError("The current checkout is not the approved candidate")
    # A matching HEAD or candidate.txt alone cannot identify a modified test copy.
    approved = {
        name: subprocess.check_output(["git", "cat-file", "blob", f"{head}:{name}"], cwd=candidate)
        for name in TEST_FILES
    }
    verify_files(candidate, approved)
    result = {"status": "passed", "versions": {"app": head}, "evidence": {"commit": head}}

    if phase == "build_check":
        for name in EDITABLE:
            compile(approved[name], name, "exec")
        result["evidence"]["check"] = "Python compilation"
    elif phase == "deploy_check":
        staging.mkdir(parents=True, exist_ok=True)
        for name, content in approved.items():
            (staging / name).write_bytes(content)
        verify_files(staging, approved)
        (staging / "candidate.txt").write_text(head + "\n", encoding="utf-8")
        result["evidence"]["check"] = "Copied approved checkout to a separate local test directory"
    elif phase == "acceptance":
        if (staging / "candidate.txt").read_text(encoding="utf-8").strip() != head:
            raise ValueError("The test directory belongs to a different candidate")
        verify_files(staging, approved)
        cases = []
        for label, test in CASES.items():
            process = subprocess.run([sys.executable, "-B", "-m", "unittest", f"test_returns.{test}"],
                                     cwd=staging, capture_output=True, text=True, encoding="utf-8")
            cases.append({"id": label, "status": "failed" if process.returncode else "passed"})
            if process.returncode:
                print(process.stderr, file=sys.stderr)
        verify_files(staging, approved)
        result["status"] = "failed" if any(case["status"] == "failed" for case in cases) else "passed"
        result["cases"] = [*cases, {"id": "audit-receipt-manually", "status": "manual"}]
        result["evidence"]["check"] = "Nine automated tests and a receipt audit"
    return result


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    mode, *args = sys.argv[1:]
    if mode == "execute":
        return run_editor(args[0], sys.stdin.read())
    if mode == "verify":
        return verify_slice()
    request = json.load(sys.stdin)
    result = run_planner(args[0], request) if mode == "plan" else check_candidate(request, *map(Path, args))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
