# 工作记录

（小步追加：时间 / 动作 / 结果）

- 2026-12-04 16:02 CST：占场分队确认 quota（0/5 当日，可提交，盲轮 1 截止 2026-12-05 08:25 CST）、下载校验 kit、创建公开仓 kongfuchongerhao/entry-roblox-20261204（初始提交 20ee7cb）。该分队未写代码、未开录制。
- 2026-12-04 16:17 CST：录制启动（recording 01a24022-61a4-72c8-a1a2-5d2844d66d0c，PID 14237），构建会话在其后新开。
- 2026-12-04 16:21-16:26 CST：巡逻并行分队留下一个 main.py 初版（4109 字节，权重占位符 WEIGHTS=None，未提交）。该初版只作参考起点，未直接采用。
- 2026-12-04 16:27-16:40 CST：本会话重做数据分析与拟合。12 个练习快照（68 个 breakout / 2257 个合格非 breakout）：平台 drift 可干净区分无爆发周（-0.146..-0.178）与有爆发周（-0.085..+0.220）；log-slope、last3、favshare、session 为强信号；maxshare>0.45 且非零天数>=5 的单日 spike 全部不是 breakout（68 个 breakout 无一触发）。logistic 回归（Adam、类别加权、L2）训练 AUC 0.952。
- 2026-12-04 16:40-16:50 CST：决策规则调参（官方 checker 公式验算）：spike veto 0.35、新上线折扣（viral 0.9 / normal 0.6 / quiet 0.3）、drift 门 -0.115、名单上限（viral 10 / normal 7 / quiet 4）、阈值 0.7。开发集 84/100 分：ex1 1.0、三个无爆发周 1.0、9 个爆发周 7 个过 0.4 线（仅 p02 0.168、p06 0.327 未过）。
- 2026-12-04 16:50 CST：本会话重写 main.py（9154 字节，15 特征 logistic + 上述决策规则），官方 checker 复核 11/13 通过，与验算一致；两次运行字节相同，确定性通过。README 换官方模板（三枚 live badge + bounty 链接），WORKLOG 补记。
- 待办：grade-local、bundle + check、推 main、总包终审后提交（盲轮 1 截止 2026-12-05 08:25 CST）。
- 2026-12-04 16:52 CST：kit check 通过（5 passed / 0 failed / 16 skipped，5 项提交时核查），LICENSE MIT、entrypoint main.py、8 文件 14,604 字节均在限额内；repo About 已设（homepage=bounty 页，topics makefun/ai-agents/bounties/games）。
- 2026-12-04 16:55 CST：首次 grade-local 全 0 分——process 驱动下无字面 /input、stdin 关闭，程序跌入 stdin 空读崩溃。查 harness 源码确认：用例目录由 MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR 环境变量交代。修复 main.py（argv > 环境变量 > /input），空 stdin 改为明确报错退出；harness 布局模拟验证通过。
- 2026-12-04 17:00 CST：修复提交 399d5f0 推 main。grade-local（process 驱动，Python 3.13.18）重跑：84/100 分，11/13 通过（仅 p02、p06 未过），与官方 checker 一致；两次执行字节相同（L1 复核通过）；压缩大小 4401.484 字节；无超时标志。check 重跑：5 passed / 0 failed。
- 2026-12-04 17:05 CST：构建完成，待总包终审后提交。封存录制前须先导出 usage（见 PLAN/录制日志）：本会话的 usage 行在本轮结束时才写入 muse.db，导出与封存须在报回后的下一轮做。
- 2026-12-05 20:30-20:45 CST：Bolt 红队报告进仓（redteam/REDTEAM.md、REDTEAM-REPORT.md，未提交）：复跑 84/100 与 WORKLOG 一致；弱点：新上线 17/68 一个没中（折扣×阈值禁令）、模型重量级轻斜率（高量级平顶游戏挤占名单）、drift 门裕度薄。
- 2026-12-05 20:50-22:00 CST：v2 构建（分支 v2，经理 497 号令，盲轮 2 截止 2026-12-06 06:12 CST）。先补红队要的三条数据（本地实测）：(1) p02 quiet 周（drift -0.0287）名单 4 命中 1，p06 normal 周（drift +0.0305）名单 7 命中 3；(2) 68 个练习爆发里 17 个是新上线（quiet p01 1/p02 1，normal p05 2/p06 2，viral p07 5/p08 1/p09 5）；(3) drift 门留一法稳定：去掉任一周重定门只漂移 ±0.007（-0.1160..-0.1086），门 -0.115 不动；drift 中位数参与游戏数每案 90–125，n<20 的护栏在练习集上永不触发。
- v2 改动（main.py，均本地 grade-local 实测）：(a) 排序键乘斜率因子 0.5+0.5*clamp(log-slope*3,0,1)，只改排序、不改阈值与名单上限；(b) 会话 ≥20 分钟的新上线免折扣（g245 会话 21.1、g75302 会话 37.6 能进；g29550 会话 9 仍折扣）；(c) drift 不可测时（无老游戏满 14 天）返回 None、按 quiet 档保守处理，不再用 0.0 冒充 normal 周（ex1 即此情形，分数不变）；(d) 文档数 8→7（main.py docstring + README，P2-1）。
- v2 实测（官方 grade-local，process 驱动，Python 3.13.18，kit level 101）：92/100 分，12/13 通过，仅 p04 0.393 未过。分案：p02 0.168→0.637、p06 0.327→0.689 双过；p07 0.558→0.747、p08 0.688→0.845、p09 0.463→0.525 齐涨；其余周全过。L1 复核字节一致。action_log_sha256 d8be8afd4e20e91566f0ac9eee659a856e467a26763517fda9fece45ee801bc4。
- 消融验证（只认实测）：单用免折扣 84 分（p02 仍 0.168——g245 进来只换掉同分位的 g59995）；单用斜率因子 84 分（p02 0.390 未过、p06 过）；两者合用才 92 分。斜率因子放阈值前（Variant D）崩到 60 分（quiet 周空名单）——已否决。veto 0.35、阈值 0.7、名单上限、drift 门数值均未动（实测证据：68 个爆发无一触发 veto，g80236 被 veto 挡掉是对的；p04 的 3 个漏网爆发里 2 个在阈值下、1 个模型分 0.06，不可追）。
- p04 代价说明：v1 0.412 擦线过，v2 0.393 擦线未过——斜率因子把 g93851 从第 3 名挤到第 4 名（g93164 斜率 0.125 vs g93851 0.110，0.015 的斜率差翻了顺序）。试过 floor 0.7、scale 2 两个温和版，p04 同为 0.393 不变；为救这 0.007 再调参数属于对 12 周练习集的过拟合，不做。净账：+16（p02、p06）-8（p04）=+8。
- 未做：P1-2 删共线列重拟合（仓里无训练管线，截止前夜不做大重构，留待以后）；drift 灰区短名单（练习集无一周落入灰区，无法验证，对称风险，不做）。
- 待办：总包终审 → 合 main → bundle（v1 会话 + 本 v2 会话）→ check → 赶 06:12 前投稿 entry 2。提交仍需 --keypair 显式签名 v2。
