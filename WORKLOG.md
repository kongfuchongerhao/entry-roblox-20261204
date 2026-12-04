# 工作记录

（小步追加：时间 / 动作 / 结果）

- 2026-12-04 16:02 CST：占场分队确认 quota（0/5 当日，可提交，盲轮 1 截止 2026-12-05 08:25 CST）、下载校验 kit、创建公开仓 kongfuchongerhao/entry-roblox-20261204（初始提交 20ee7cb）。该分队未写代码、未开录制。
- 2026-12-04 16:17 CST：录制启动（recording 01a24022-61a4-72c8-a1a2-5d2844d66d0c，PID 14237），构建会话在其后新开。
- 2026-12-04 16:21-16:26 CST：巡逻并行分队留下一个 main.py 初版（4109 字节，权重占位符 WEIGHTS=None，未提交）。该初版只作参考起点，未直接采用。
- 2026-12-04 16:27-16:40 CST：本会话重做数据分析与拟合。12 个练习快照（68 个 breakout / 2257 个合格非 breakout）：平台 drift 可干净区分无爆发周（-0.146..-0.178）与有爆发周（-0.085..+0.220）；log-slope、last3、favshare、session 为强信号；maxshare>0.45 且非零天数>=5 的单日 spike 全部不是 breakout（68 个 breakout 无一触发）。logistic 回归（Adam、类别加权、L2）训练 AUC 0.952。
- 2026-12-04 16:40-16:50 CST：决策规则调参（官方 checker 公式验算）：spike veto 0.35、新上线折扣（viral 0.9 / normal 0.6 / quiet 0.3）、drift 门 -0.115、名单上限（viral 10 / normal 7 / quiet 4）、阈值 0.7。开发集 84/100 分：ex1 1.0、三个无爆发周 1.0、9 个爆发周 8 个过 0.4 线（仅 p02 0.168、p06 0.327 未过）。
- 2026-12-04 16:50 CST：本会话重写 main.py（9154 字节，15 特征 logistic + 上述决策规则），官方 checker 复核 11/13 通过，与验算一致；两次运行字节相同，确定性通过。README 换官方模板（三枚 live badge + bounty 链接），WORKLOG 补记。
- 待办：grade-local、bundle + check、推 main、总包终审后提交（盲轮 1 截止 2026-12-05 08:25 CST）。
