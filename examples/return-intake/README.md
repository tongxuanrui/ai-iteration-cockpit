# 练习项目：退货包裹先到了，申请还没填

旧版退货系统查不到申请就拒收。新版允许先收件，之后再关联申请。重复扫码和重复提交都只记录一次，首次收件时间保持不变。

练习会调用 GitHub Copilot CLI 生成方案、任务说明并修改代码。示例预先指定两个文件和先后顺序。使用虚构数据和独立 Git 项目，测试和发布都在本机确认，不会创建远端 PR、改动 `main` 分支或部署到生产环境。只想看操作界面，可以先跑[离线盘点演示](../../docs/iteration-walkthrough.zh-CN.md#启动离线演示)。

## 开始练习

准备 Python 3.11+、Git 和已登录的 GitHub Copilot CLI。在驾驶舱项目根目录执行。若系统使用 `python3`，替换命令开头的 `python`。练习目录 `../return-practice` 需要为空或尚不存在。

```sh
python -B examples/return-intake/prepare.py ../return-practice
python -B ../return-practice/return-desk/scenario.py --baseline
```

若找不到 Copilot CLI，给第一条命令加 `--copilot "<可执行文件绝对路径>"`。第二条命令应显示「旧流程拒收。当前收件记录：0 条。」查看[已确认的需求](requirement.md)，用刚生成的配置启动驾驶舱。

```sh
python -B -m delivery_orchestrator --state-dir ../return-practice/state run --config ../return-practice/setup/delivery.json --requirement ../return-practice/setup/requirement.md --title "让退货包裹先收件，再补关联申请" --ui
```

打开终端打印的本地地址，记下迭代编号，保持终端运行。以下每张卡片都需要在**待拍板**里选择选项，再点**确认答复**。

## 完成这一轮

1. 到**需求与技术方案**核对保留原收件记录的规则，批准技术方案。再到**切片编排**确认先改收件 `receipts.py`、后改关联 `matching.py`，批准「确认冻结此切片计划」。
2. 等集成完成，核对**候选版本证据**里的 `app` 提交号。依次批准「批准创建测试请求」和「确认测试请求已合入」。示例检查代码能否编译，把候选代码和测试复制到 `../return-practice/test-environment/`，再运行 9 项自动测试。
3. 等待「处理验收用例 · audit-receipt-manually」出现。另开一个终端，在驾驶舱项目根目录执行下方命令。

   ```sh
   python -B ../return-practice/test-environment/scenario.py
   ```

4. 检查重扫后只有一条记录、错误关联被拒绝、首次收件时间仍为 09:15，最终关联 R-101。核对通过后，选择「确认人工验收证据」，把实际结果写进「补充说明或证据」。提交后查看**验收与延后项**，确认 10 项都已通过。
5. 将测试目录的 `candidate.txt` 与网页提交号核对。依次批准「批准创建发布请求」和「确认发布请求已合入」。在「确认生产签收并填写证据」选「批准」，注明本地练习、核对的版本和结果，提交后等待「交付完成」。

按 `Ctrl+C` 关闭服务。用 `python -B -m delivery_orchestrator --state-dir ../return-practice/state status 迭代编号` 查找 `candidates.app`。在 `../return-practice/return-desk/` 按[取回候选提交](../../docs/setup.zh-CN.md#取回本地验收通过的提交)新建评审分支，核对提交号，再运行 `git diff main...HEAD` 和 `python -B -m unittest -v`。

中断后可用 `python -B -m delivery_orchestrator --state-dir ../return-practice/state serve 迭代编号` 继续。重做练习时，请给 `prepare.py` 一个新目录，并同步替换后续命令里的路径。

[图文教程与接入自己的项目](../../docs/iteration-walkthrough.zh-CN.md) · [English](../../docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli)
