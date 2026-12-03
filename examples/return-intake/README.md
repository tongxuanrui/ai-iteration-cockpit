# 练习项目：退货包裹先到了，申请还没填

这个示例让你用真实编码助手完成一轮小改动。旧版退货系统查不到申请就拒收。新版要能先收件，之后只追加申请关联。重复扫描和重复提交都只记录一次。

## 开始练习

准备 Python 3.11 或更新版本、Git 和已登录的 GitHub Copilot CLI。在 AI Iteration Cockpit 项目根目录执行。macOS 或 Linux 如果用 `python3`，将下方命令开头的 `python` 改成 `python3`。

```sh
python examples/return-intake/prepare.py ../return-practice
python ../return-practice/return-desk/scenario.py --baseline
python -m delivery_orchestrator --state-dir ../return-practice/state run --config ../return-practice/setup/delivery.json --requirement ../return-practice/setup/requirement.md --title "让退货包裹先收件，再补关联申请" --ui
```

第一条命令需要一个新建或空目录。要指定实际的 Copilot CLI 可执行文件，给第一条命令加 `--copilot "<执行文件绝对路径>"`。第二条命令应显示旧流程拒收。第三条命令启动驾驶舱，打开终端打印的地址，保持终端运行。

## 完成这一轮

1. 这份练习需求已经确认保留原收件记录。到**需求与技术方案**核对大纲，再到**待拍板**批准技术方案与切片计划。第二项依赖第一项。
2. 审核候选提交，批准创建测试请求，并确认本地测试交接。示例先检查代码能否编译，再自动创建 `return-practice/test-environment`，把本轮待验收代码复制进去，在里面运行 9 项自动测试。视频里的测试目录就是这个文件夹。
3. 等待「处理验收用例 · audit-receipt-manually」出现。另开一个终端，在驾驶舱项目根目录执行下方命令，核对原收件时间和最终关联。选「确认人工验收证据」，填入你实际看到的结果。

   ```sh
   python ../return-practice/test-environment/scenario.py
   ```

4. 批准创建本地发布请求，确认发布交接和签收。看到「交付完成」后，可以按指南将候选提交取回新的评审分支，再运行 `python -m unittest -v`。

每个练习目录用于一轮示例。可用 `python -m delivery_orchestrator --state-dir ../return-practice/state serve 迭代编号` 续跑刚才的迭代。想重跑一轮练习，给 `prepare.py` 一个新的目录。

[图文教程与接入自己的项目](../../docs/iteration-walkthrough.zh-CN.md)
