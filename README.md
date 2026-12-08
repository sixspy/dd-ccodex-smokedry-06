# 烟熏干制房

所属领域：其它垂类

子方向：其他

垂类场景：烟熏干制房。当班看的是挂杆占用热力，以及同一房次上的烟密度、湿度两条曲线。登录之后分三页：房次曲线台、挂杆热力、风味抽检。

骨架：挂杆按排位摊成占用热力，房次曲线台同时画烟密度和湿度；门磁、探头、载重、出烟阀、曲线断点、试熏可售、冷藏静置、错挂择一、越带择一、出库分预填、错源、抽湿牌、湿干同笔、清灰再开房这些仍是空桩；抢挂已经落写，见 `CUTS.md`。

## 技术栈

- 接口：Python FastAPI
- 页面：Vue 3（CDN）全中文
- 库：SQLite，文件由环境变量 `SMOKE_DB` 指定，缺省 `data/smokehouse.sqlite`
- 容器：根目录单服务 `docker compose up -d --build`，端口 **14111**

## 启动

```text
docker compose up -d --build
```

浏览器打开 `http://127.0.0.1:14116`。

本机直接跑：

```text
pip install -r requirements.txt
uvicorn backend.smokehouse.app:app --host 0.0.0.0 --port 14111
```

测试：

```text
pytest
```

登录工号 `smoke01`，口令 `smoke01`。

冷启动会把 `fixtures/` 灌进空库：三间熏房、四条房次、挂杆行列、曲线节拍、风味条、抽湿牌和一条影子搁置。

## 页面

- 登录
- 房次曲线台（烟密度 / 湿度双曲线，底下是挂杆占用热力条）
- 挂杆热力
- 风味抽检

## 后端模块

`backend/smokehouse/` 下：`rooms`、`hang_rods`、`curves`、`flavor_qc`、`mutex`、`shadow`、`auth`、`db`（建表与连接）、`seed`。空桩分在 `gates`、`curveshift`、`contention`、`choices`、`flavorhold`、`lineage`、`weigh`。

读接口前缀 `/api/smoke/`：健康检查、登录、房次、挂杆、曲线、风味样、抽湿牌、影子搁置。写入口在 `CUTS.md`，除抢挂外一律返回待写。

抢挂并发自测：先起服务，再跑 `python grab_sm_f06_rod.py --base http://127.0.0.1:14111`。两个线程同时把两袋坯送上 R-2401 的 R3C3，脚本核对只有一批挂上、后到的一袋被整笔撤销。
