CODE = '3213'
PROJECT = '节水灌溉窗口推荐'
ROLE = '园区灌溉班组长'
UI = True
MODULES = {'zone_ticket': {'label': '灌溉工单',
                 'purpose': '明确作业范围、下限水位和湿区容许量',
                 'core': 'ticket.py'},
 'probe_watermark': {'label': '探针时点回放',
                     'purpose': '按可见时间读取土湿及雨量，剔除过期和疑似坏针',
                     'core': 'watermark.py'},
 'soil_casebook': {'label': '土壤案例召回',
                   'purpose': '从完结历史中提取低冲刷可比灌溉方案',
                   'core': 'neighbors.py'},
 'watering_bans': {'label': '禁灌与时隙',
                   'purpose': '减除市政限水和园区活动时段，建立可执行连续窗口',
                   'core': 'intervals.py'},
 'water_budget': {'label': '保水预算',
                  'purpose': '从土湿、根域、雨水和阀门流量核算缺水及实际可投量',
                  'core': 'allocation.py'},
 'irrigation_agenda': {'label': '灌溉执行推荐',
                       'purpose': '根据地块急迫度、用水配额和到场通行时间组合排班',
                       'core': 'schedule.py'}}
