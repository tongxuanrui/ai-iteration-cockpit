# How to take an iteration requirement through AI-assisted software delivery

[简体中文](iteration-walkthrough.zh-CN.md) · [Project home](../README.en.md)

AI Iteration Cockpit connects requirement clarification, design, planning, coding, verification, and delivery in one iteration. This walkthrough uses a fictional warehouse cycle-count feature to show each stage and the decisions you make along the way.

## Start the offline demo

With Git and Python 3.11 or later installed, run:

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

If you already cloned the repository, open a terminal in its directory. Use `git pull` when you need to update the checkout. You can also [download the source ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main) and run the last command in the extracted project directory.

If your system uses `python3`, substitute it for `python`. Keep the terminal open and visit the printed `127.0.0.1` address if the browser does not open. The demo uses a built-in requirement, simulated execution, and simulated verification results.

## Take the requirement through delivery

1. **Clarify the requirement.** The example needs to record count variances, prevent duplicate submissions, and keep a record of how discrepancies were handled. Choose **Send to a supervisor for approval** in the decisions panel, then confirm that the design includes that rule.
2. **Review the design and plan.** Approve the design or follow the on-screen instructions to import a revision. Inspect the slices, allowed file paths, and dependencies. In this demo, freezing the plan is delegated under a recorded approval.
3. **Execute and verify the changes.** Confirm each slice review and the simulated test handoff. Inspect the commit IDs and the results for build, deployment, and acceptance.
4. **Handle acceptance and sign-off.** Choose **Retry** for the **Repeat submission guard** case to rerun its deliberately failed check. For **Variance disposition and audit review**, choose **Confirm manual evidence** and enter a demo note such as “The design calls for variance approval and an audit entry.” Submit both acceptance decisions to trigger the retry, then check that the repeated-submission case passes. Confirm the simulated release handoff and provide a sample sign-off note. The workflow ends at **Complete**.

![Cockpit showing the delivery workflow and candidate evidence](images/wms-dashboard.en.png)

## Use your own iteration requirement

Describe the change, its scope, and verifiable acceptance criteria in `requirement.md`. Register your Git checkouts and configure a coding agent and your test command. The full workflow also works with a single Git repository.

Use the default file planner if you already have the design and plan. To generate the outline, design, and slice plan from a requirement, connect a model-backed planner through a command or plugin. The coding agent makes the scoped changes. The cockpit schedules work, records approvals, and ties verification evidence to the candidate commits. With GitHub handoff configured, the cockpit can open test and release pull requests for people to merge. [Full delivery setup](full-delivery.md#configure-a-delivery) · [Adapter contracts](full-delivery.md#extend-the-workflow)
