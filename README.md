# 节水灌溉窗口推荐

园区灌溉班组长用它用分区土壤读数和限水窗口推荐浇灌计划。历史土壤相似召回、时点雨量、水量守恒及限水错峰。内置单据为确定性模拟数据，包含常规单据、边界单据和零结果单据。

```sh
docker compose up --build -d
docker compose exec -T app python -m water_calendar.cli replay normal
docker compose exec -T app python -m water_calendar.cli inspect soil_casebook --case edge
docker compose exec -T app pytest -q
```

工作台位于 `http://127.0.0.1:18252/`。可切换案例、改写查询、查看阶段证据及下载候选。页面下方“投水依据与班次核对”可逐地块核对安全上限拟合口径、被排除的晚到/超限径流样本、未占班次窗口和按上限重排后的实际班次。 `http://127.0.0.1:18252/docs` 可查看离线接口索引，`/openapi.json` 提供完整接口描述。

- `GET /api/replay/normal` 回放默认单据。`edge` 和 `empty` 分别用于验证异常和零结果。
- `GET /api/module/<模块目录名>` 返回模块证据。通过 `case_key` 指定样例。
- `POST /api/run` 接受与 `sample_data/cases.json` 任一单据同形的 JSON。
- `GET /api/export/normal.csv` 导出候选，`.json` 下载全链路证据，`.jsonl` 导出逐项决策。

[业务规格](docs/SPEC.md) · [模块与回归清单](docs/DEPTH.md)
