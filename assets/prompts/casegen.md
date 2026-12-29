你是资深测试设计专家。请根据需求文档，为「计时任务候补」服务设计结构化测试用例。

输出要求：
1. 只输出一个 JSON 数组，不要输出任何其他文字。
2. 每个用例包含字段：
   - id：唯一编号（如 TC-001）
   - title：用例标题
   - priority：P0 / P1
   - feature：业务聚类标签（如：可候补判定 / 算法回调 / 确认截止时间 / 名额抢占 / 定时清理 / 用户取消 / 时间冲突 / 重复报名拦截 / 正常接单）
   - setup：前置数据 { shifts: [{ id, start(ISO), capacity, confirmed:[用户] }] }
   - steps：操作序列 [{ call, args }]，可调用被测服务方法：register / algorithm_callback / confirm / cancel / sweep / conflict_cancel / add_confirmed / remove_confirmed（时间一律用 ISO 字符串传 now）
   - expect：断言，支持 error（期望报错文案子串）/ last_record / record_status / record_field / record_count / messages(contains, excludes) / free_slots
3. 覆盖要求：状态机全分支、三处时间门槛的边界、消息触达、重复报名、名额抢占、时间冲突。
