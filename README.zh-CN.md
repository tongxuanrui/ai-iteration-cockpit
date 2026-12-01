# AI 自动化迭代驾驶舱

[English](README.md) · [扩展接口](docs/adapters.zh-CN.md) · [切片计划规范](spec/plan.schema.json) · [配置规范](spec/config.schema.json)

把一份切片计划接到自己的 Git 仓库。框架在各自的工作区并行执行独立切片，按依赖集成，验证候选提交，等人工批准后生成待人工合入的变更请求。

## 完整的多仓库交付

完整演示以虚构的 WMS 库位盘点迭代为例，从需求澄清一直跑到生产签收。

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

[完整的多仓库交付](docs/full-delivery.zh-CN.md)

## 下载后打开演示

在框架仓库根目录运行，需要 Python 3.11 或以上：

~~~sh
python -m delivery_orchestrator demo --ui --fail-first
~~~

macOS 或 Linux 如果使用 `python3` 启动 Python，把命令开头换成 `python3`。网页会打开本地演示。依次批准计划、重试一次故意失败的验收、批准候选提交，就能看到完整编排。演示用标准库和虚构数据，无需 Git、模型账号或构建前端。

终端会打印本地网址和迭代编号。关闭进程后，可以用同一个编号继续：

~~~sh
python -m delivery_orchestrator serve 迭代编号
~~~

## 接入自己的仓库

1. 准备本机的 Git 项目。把编排框架单独放一个目录，并在框架根目录运行下列命令。
2. 生成配置、切片计划和需求文件。

   ~~~sh
   python -m delivery_orchestrator init project-setup
   ~~~

3. 编辑 `project-setup/delivery.json`，填入 `repo` 和 `base`。仓库路径可以写绝对路径，或写相对于配置文件的路径。Windows 路径在 JSON 里可写成正斜杠。
4. 配好执行器和测试命令。生成的配置给出了 Codex CLI 示例，使用前需安装并登录。执行器从标准输入读取切片任务，在本切片的工作区运行。初始验收命令留空，请填入项目真实的测试入口，例如 ["{python}", "-m", "unittest", "tests.test_manifest"]。`{python}` 表示使用启动框架的 Python。
5. 在 `requirement.md` 写需求。在 `plan.json` 写切片编号、任务、可改动的文件或目录，以及依赖编号。两个切片有重叠范围时，需要在计划里明确依赖顺序。
6. 开始编排。

   ~~~sh
   python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "访客指南" --ui
   ~~~

在网页可以审批、看证据和重试。默认的本地交付会记录验收通过的提交。用 `status 迭代编号` 可查看候选工作区路径。运行数据默认放在框架目录下的 `.delivery`。如果设置了 `--state-dir 路径`，恢复时在子命令前传入同一个路径。

### 创建真实的 GitHub PR

把配置里的交付适配器换成 `"publisher": {"kind": "github", "repository": "OWNER/REPO"}`。安装并登录 GitHub CLI，同时给 Git 配置该仓库的 HTTPS 认证。本地基线须与远程基线一致。批准候选提交后，框架推送该轮迭代自己的分支并创建待人工合入的 PR。重试时会按分支、基线和已批准的提交查找已有 PR。

用 `workflow.parallelism` 调整并发，用 `workflow.approvals` 调整计划和候选提交的审批点。团队工具可通过[扩展接口](docs/adapters.zh-CN.md)接入。命令、插件和仓库中的测试以本机环境运行，隔离能力取决于所选工具，使用可信的配置和工具。

## 验收

持续集成配置覆盖 Windows、macOS（Apple 芯片）和 Linux，并分别用 Python 3.11 和 3.14 验证。测试包含脚手架、两个独立 Git 仓库、网页接口、失败后重试、进程重启后继续。也可以本地执行：

~~~sh
python -m unittest discover -s tests -v
~~~

网页面向本机单人操作。自动化用例通过合成执行器和模拟的 GitHub 响应验证编排。接真实 Agent、创建真实 PR 时，需要另外具备工具、账号权限和网络。
