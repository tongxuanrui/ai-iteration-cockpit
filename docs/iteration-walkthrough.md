# How to take an iteration requirement through AI-assisted software delivery

[简体中文](iteration-walkthrough.zh-CN.md) · [Project home](../README.en.md) · [Team pilot guide](pilot.md)

The first 24 seconds show how teams can connect [their existing agents](agents.md) and check the revision under test. Follow the [return intake exercise](#return-intake-with-github-copilot-cli) to change code with GitHub Copilot CLI, try the [offline warehouse demo](#start-the-offline-demo) with simulated agents, or [connect your own project](#use-your-own-iteration-requirement).

## Return intake with GitHub Copilot CLI

A parcel arrives before the customer submits a return request. The old code rejects it. The [new requirement](../examples/return-intake/requirement.md) allows staff to register the parcel now and link the request later. A second scan must preserve the original receipt and timestamp.

Use Python 3.11+, Git and a signed-in GitHub Copilot CLI. This exercise calls Copilot to prepare a design, describe the tasks and edit real code in an isolated practice project. The example fixes the file scope and task order. The data is fictional. Test and release handoffs are local confirmations. They leave `main` unchanged and do not open a GitHub PR or deploy to production.

[Download the 3 min 29 s Mandarin walkthrough](https://github.com/tongxuanrui/ai-iteration-cockpit/raw/refs/heads/main/docs/media/return-intake.zh-CN.mp4) · [Chinese subtitles](media/return-intake.zh-CN.srt)

With a local checkout, open `docs/media/return-intake.zh-CN.mp4`. The recording skips time spent waiting for the model. Expect different commit IDs, port numbers, and wording in your run.

| Time | Action |
| --- | --- |
| 00:00 | See how WorkBuddy, the coding agent and the cockpit share tasks. |
| 00:09 | [Choose the tools](agents.md) for planning and coding. |
| 00:16 | See why a report for an older revision stops delivery. |
| 00:24 | Review the approved requirement in the Copilot exercise. |
| 00:44 | Prepare the project and reproduce the old behavior. |
| 00:51 | Start the iteration with a local requirement and configuration. |
| 01:03 | Review the proposed design. At 01:34, check the two preset tasks. |
| 02:05 | Confirm the local test handoff. |
| 02:29 | Run the parcel scenario and check the original receipt. |
| 02:53 | Enter your results and check that all nine automated tests and the manual check passed. |
| 03:07 | Compare the full commit ID in `test-environment/candidate.txt` with the one shown for `app` before signing off locally. |
| 03:21 | Review the diff and rerun the tests on a review branch in `return-desk`. |
| 03:23 | [Connect your own project](#use-your-own-iteration-requirement). |

### Prepare the practice project

Run the commands from the cockpit repository root. Use `python3` in place of `python` if needed. The sibling directory `../return-practice` must be new or empty. If the CLI is missing from your PATH, append `--copilot "<absolute path to the executable>"` to the first command.

~~~sh
python -B examples/return-intake/prepare.py ../return-practice
python -B ../return-practice/return-desk/scenario.py --baseline
~~~

The scenario prints Chinese messages. The baseline ends with `旧流程拒收。当前收件记录：0 条。` (rejected, zero receipts). Review the requirement in `../return-practice/setup/requirement.md`, then start the iteration.

~~~sh
python -B -m delivery_orchestrator --state-dir ../return-practice/state run --config ../return-practice/setup/delivery.json --requirement ../return-practice/setup/requirement.md --title "Receive a parcel before the return request" --ui
~~~

### Review the work and verify the outcome

Open the printed local URL, save the iteration ID and keep the terminal running. In **Decisions**, choose an option and select **Confirm answer** on each card.

1. **Review the design.** Check that linking a request preserves the first receipt. Approve the design. Check the plan and approve freezing it. The first task changes `receipts.py`, then the second changes `matching.py`.
2. **Hand off to testing.** After integration, check the candidate commit for `app`. Approve preparation of the test request, then confirm the local test handoff on the next card. The exercise checks Python compilation, copies the candidate and tests to `../return-practice/test-environment/` and runs nine automated tests there.
3. **Check a sample parcel.** When `audit-receipt-manually` appears, open another terminal in the cockpit root and run the following command.

   ~~~sh
   python -B ../return-practice/test-environment/scenario.py
   ~~~

   Check that a second scan leaves one receipt, an unrelated request is rejected and the final line still shows **09:15** and **R-101**. If these checks pass, choose **Confirm manual evidence**, enter what you observed under **Evidence or reason** and submit the card.
4. **Finish the local handoff.** Check all ten cases under **Acceptance and follow-up**. Compare `../return-practice/test-environment/candidate.txt` with the candidate commit. Approve the release request, confirm the local release handoff, then sign off with a note identifying the local exercise and the version you checked.

At **Complete**, press `Ctrl+C` to stop the server. To resume an interrupted run, use `python -B -m delivery_orchestrator --state-dir ../return-practice/state serve ITERATION_ID`. To inspect the code, run the same command with `status` in place of `serve`, find `candidates.app.workspace` and [fetch the candidate](setup.md#bring-a-locally-verified-commit-back-to-your-project) into a review branch in `../return-practice/return-desk/`. Verify the commit matches `candidates.app.commit`, then run `git diff main...HEAD` and `python -B -m unittest -v` there.

## Start the offline demo

This separate warehouse management system (WMS) demo uses simulated agents and test results. You make the decisions in the dashboard. With Python 3.11+ and a copy of the source, run just the last command from the cockpit root. To clone with Git first, run all three.

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui
~~~

If you already cloned the repository, open a terminal in its directory. Use `git pull` when you need to update the checkout. You can also [download the source ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main), extract it and find the directory containing both `README.md` and the `delivery_orchestrator` folder. Double-click `start-demo.cmd` on Windows or run the last command above.

If your system uses `python3`, substitute it for `python`. Keep the terminal open and visit the printed `127.0.0.1` address if the browser does not open. The demo uses a built-in requirement, simulated execution, and simulated verification results.

Run `python -m delivery_orchestrator --version` to check both versions. If you see `No module named delivery_orchestrator`, check the working directory. To resume, run `python -m delivery_orchestrator serve ITERATION_ID` in the original directory, replacing `ITERATION_ID` with the value printed after `Iteration`.

Add `--no-browser` to prevent the browser from opening automatically. Omit `--full` to try the basic workflow.

## Take the requirement through delivery

Choose an option and click **Confirm answer** on each card. On a narrow screen, expand **Delivery workflow** to see all the steps. The links in **Decisions** take you to the relevant panels.

1. **Clarify the requirement.** The system lists 12 items, but you count 11. Choose **Send to a supervisor for approval** in the decisions panel, then confirm that the design includes that rule.
2. **Review the design and plan.** Approve the design or follow the on-screen instructions to import a revision. Inspect the slices, allowed file paths, and dependencies. In this demo, freezing the plan is delegated under a recorded approval.
3. **Review the changes.** Review all four tasks as they appear. Approve each one separately.
4. **Confirm the simulated test handoff.** Inspect the commit IDs and check the build and deployment results in **Candidate evidence**.
5. **Verify the outcome.** The repeat submission check has passed. For **Variance disposition and audit review**, choose **Confirm manual evidence** and enter a note such as “The design calls for supervisor approval and an audit entry.”
6. **Confirm the simulated release handoff.** Review the results in **Acceptance and follow-up**, then approve the handoff.
7. **Sign off.** Choose **Approve** and enter a note such as “I checked the candidate versions and passing results.” At **Complete**, press `Ctrl+C` in the terminal to stop the demo. No code has been deployed.

**Optional retry exercise**

Start another run with `python -m delivery_orchestrator demo --full --ui --fail-first`. At step 5, choose **Retry** on the failed **Repeat submission guard** card. Submit the manual evidence on the other card as usual. The check runs again once both decisions are in. Look for the result under **Acceptance and follow-up**.

![Cockpit showing the delivery workflow and candidate evidence](images/wms-dashboard.en.png)

<details open>
<summary>Requirements and technical design</summary>

View and download the requirement outline and technical design.

During design review, import a revised design and check its current version.

![Requirement outline, technical design, and current design version](images/wms-design.en.png)

</details>

<details open>
<summary>Cross-repository slice orchestration</summary>

Independent service and console tasks can run in parallel. Dependent slices wait for their prerequisites.

Each card shows its Git repository and allowed paths. Completed steps and the commit appear as they become available.

![Four slices across two repositories grouped by dependency level](images/wms-slices.en.png)

</details>

## Use your own iteration requirement

For model-generated plans, follow [the Qwen and Tencent setup](agents.md#plan-with-qwen-and-code-with-tencent). If you have an approved design and task plan, use the file-based setup below. Choose one approach.

Run `python -B -m delivery_orchestrator init project-setup-full --full` from the cockpit root. Edit the generated files in `project-setup-full/`. The return exercise's adapter and tests are specific to its two Python files.

1. In `delivery.json`, set each repository's path relative to that file and use existing local branches for `base`, `test_base` and `release_base`. For a single project, keep `app` and remove `data`.
2. Fill in `requirement.md`. The default file planner reads `outline.md`, `design.md`, `questions.json` and `plan.example.json`. For the single-project setup, remove the `contract` task targeting `data` and remove `contract` from the remaining task's `needs`. Set the task and allowed paths to match your project. Set `workflow.delegate` to `[]` if you want to approve the plan separately. To generate plans from requirements, configure a [model-backed planner](full-delivery.md#extend-the-workflow).
3. Configure an authenticated coding agent in `executor` (the template uses Codex CLI). Fill in the empty `slice_verifier.command` array. For example, if `python -B -m unittest -v tests.test_reimbursement` runs the intended tests in your target checkout, use `["{python}", "-B", "-m", "unittest", "-v", "tests.test_reimbursement"]`. The interpreter running the cockpit must have the dependencies for that test.
4. Arrange for your tools to [write verification reports](full-delivery.md#supply-local-verification-reports) to `evidence/build_check.json`, `evidence/deploy_check.json` and `evidence/acceptance.json`, or configure command or plugin adapters. The default workflow waits for these reports even when the slice tests pass.

Keep `forge.kind` set to `local` for your first run. Start the iteration from the cockpit root.

~~~sh
python -B -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "Resume expense review after documents arrive" --ui
~~~

For [GitHub delivery](full-delivery.md#configure-a-delivery), configure Git HTTPS authentication, sign in to GitHub CLI and set each repository's `forge` to `{"kind":"github","repository":"OWNER/REPO"}`. Use distinct test and release targets. The cockpit opens PRs and observes human merges. Your build, deployment and acceptance tools still supply the evidence.
