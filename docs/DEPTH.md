# 节水灌溉窗口推荐深度登记

- 领域：AI/ML - 搜索与推荐
- 规模：小型
- 使用者与场景：园区灌溉班组长用分区土壤读数和限水窗口推荐浇灌计划。

## 功能模块

| 模块 | 使用者动作 | 入口 | 核心文件 | 测试 |
|---|---|---|---|---|
| M1 灌溉工单 | 明确作业范围、下限水位和湿区容许量 | `GET /api/module/zone_ticket` | `src/water_calendar/zone_ticket/ticket.py` `src/water_calendar/zone_ticket/service.py` `src/water_calendar/zone_ticket/contracts.py` | `tests/test_zone_ticket.py` |
| M2 探针时点回放 | 按可见时间读取土湿及雨量，剔除过期和疑似坏针 | `GET /api/module/probe_watermark` | `src/water_calendar/probe_watermark/watermark.py` `src/water_calendar/probe_watermark/service.py` `src/water_calendar/probe_watermark/contracts.py` | `tests/test_probe_watermark.py` |
| M3 土壤案例召回 | 从完结历史中提取低冲刷可比灌溉方案 | `GET /api/module/soil_casebook` | `src/water_calendar/soil_casebook/neighbors.py` `src/water_calendar/soil_casebook/service.py` `src/water_calendar/soil_casebook/contracts.py` | `tests/test_soil_casebook.py` |
| M4 禁灌与时隙 | 减除市政限水和园区活动时段，建立可执行连续窗口 | `GET /api/module/watering_bans` | `src/water_calendar/watering_bans/intervals.py` `src/water_calendar/watering_bans/service.py` `src/water_calendar/watering_bans/contracts.py` | `tests/test_watering_bans.py` |
| M5 保水预算 | 从土湿、根域、雨水和阀门流量核算缺水及实际可投量 | `GET /api/module/water_budget` | `src/water_calendar/water_budget/allocation.py` `src/water_calendar/water_budget/service.py` `src/water_calendar/water_budget/contracts.py` | `tests/test_water_budget.py` |
| M6 灌溉执行推荐 | 根据地块急迫度、用水配额和到场通行时间组合排班 | `GET /api/module/irrigation_agenda` | `src/water_calendar/irrigation_agenda/schedule.py` `src/water_calendar/irrigation_agenda/service.py` `src/water_calendar/irrigation_agenda/contracts.py` | `tests/test_irrigation_agenda.py` |

## 陷阱登记

| TRAP | 现象 | 朴素实现会怎样 | 本项目处理 | 处理位置 | 测试 |
|---|---|---|---|---|---|
| TRAP-42 | 探针迟报 | 补录读数泄漏到历史回放 | 按到库时间和测量时间冻结可见记录 | `src/water_calendar/probe_watermark/watermark.py` | `tests/test_probe_watermark.py::test_future_arrival_cannot_change_history` |
| TRAP-35 | 可比案例全被掩码 | 空集权重归一除零 | 走保守水位上限，并输出无案例状态 | `src/water_calendar/soil_casebook/neighbors.py` | `tests/test_soil_casebook.py::test_all_masked_cases_use_conservative_limit` |
| TRAP-23 | 限水端点接壤 | 相邻窗口被错误截断 | 禁止区间和营业时段统一采用左闭右开 | `src/water_calendar/watering_bans/intervals.py` | `tests/test_watering_bans.py::test_touching_endpoints_do_not_close_adjacent_slot` |
| TRAP-53 | 批次追加不可能执行的地块 | 跨地块全量归一改变已存在的排序 | 地块收益基于独立读数且先进行配额可行约束 | `src/water_calendar/irrigation_agenda/schedule.py` | `tests/test_irrigation_agenda.py::test_unavailable_batch_addition_does_not_change_plan` |
