# 烟熏干制房 · 15 切口空桩

主链路已经接通：登录、列房次、挂杆热力、烟密度湿度曲线、种子。下表除第 6 刀外，其余每刀都有一个独立文件，接口能点到，返回待写，不改库。

| 序号 | 切口 | 空桩文件 | 接口 |
| --- | --- | --- | --- |
| 1 | 熏房门磁扣未合禁落正式烟密度曲线点 | `backend/smokehouse/gates/door_latch.py` | POST `/api/smoke/gates/door-latch/official-point` |
| 2 | 湿度探头漂移超阈禁启动干制计时 | `backend/smokehouse/gates/probe_drift.py` | POST `/api/smoke/gates/probe-drift/start-dry-clock` |
| 3 | 挂杆载重未复核禁升降挂架 | `backend/smokehouse/gates/rod_load_review.py` | POST `/api/smoke/gates/rod-load/raise-rack` |
| 4 | 出烟阀半开禁写风味抽检合格戳 | `backend/smokehouse/gates/vent_half.py` | POST `/api/smoke/gates/vent/flavor-pass-stamp` |
| 5 | 曲线断点禁用班末均值填平入库 | `backend/smokehouse/curveshift/gap_fill.py` | POST `/api/smoke/curveshift/gap-fill/shift-mean` |
| 6 | 同挂杆号双路抢挂生坯 | `backend/smokehouse/contention/dual_hang.py` | POST `/api/smoke/contention/dual-hang`（已落写，见下） |
| 7 | 试熏批被库页标成可售成品 | `backend/smokehouse/contention/trial_sale.py` | POST `/api/smoke/contention/trial-sale-mark` |
| 8 | 冷藏静置未满点禁开第二段熏程 | `backend/smokehouse/contention/chill_hold.py` | POST `/api/smoke/contention/second-smoke` |
| 9 | 错挂生坯须整杆回退或影子隔离择一 | `backend/smokehouse/choices/mis_hang.py` | POST `/api/smoke/choices/mis-hang` |
| 10 | 烟密度越带须整房停熏或单杆摘除择一 | `backend/smokehouse/choices/density_band.py` | POST `/api/smoke/choices/density-band` |
| 11 | 风味样未回前禁预填出库风味分 | `backend/smokehouse/flavorhold/prefill_outbound.py` | POST `/api/smoke/flavorhold/prefill-outbound` |
| 12 | 生坯批次跨房错挂致错源检定 | `backend/smokehouse/lineage/cross_room_lot.py` | POST `/api/smoke/lineage/cross-room` |
| 13 | 双请求抢抽湿机位占用牌 | `backend/smokehouse/lineage/dehumidifier_token.py` | POST `/api/smoke/lineage/dehumidifier-token` |
| 14 | 入熏湿重与出熏干重须同笔对齐 | `backend/smokehouse/weigh/wet_dry_align.py` | POST `/api/smoke/weigh/wet-dry-align` |
| 15 | 清灰未完成禁开下一房次 | `backend/smokehouse/weigh/ash_clearance.py` | POST `/api/smoke/weigh/ash-next-run` |

满点与否按该房次曲线末点对照静置截止，不看服务器墙上的时钟。择一的两条分别是：错挂用「整杆回退」或「影子隔离」；越带用「整房停熏」或「单杆摘除」。这两处择一还不会落库。

第 6 刀「同挂杆号双路抢挂生坯」已经落写：占杆收成单选，同一房同一天先选的路线固定，甲路把占杆牌和挂坯行锁进同一笔事务，杆上已有坯或另一路先到就整笔撤销；乙路先把草案收进影子匣，确认杆空再同笔升正，升正前正式区不加行。两个路径任选一条，不许混用，也不许两笔并存。挂杆热力只认升正后的正式挂载，空杆保持暗底。
