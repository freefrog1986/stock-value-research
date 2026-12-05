# scripts/ · 报告构建与校验脚本

待建。参照 `reits-industrial-park/scripts/` 的组织方式：

- 脚本幂等、路径可配置（默认以 `scripts/` 上一级为报告目录）
- 数据加工中间结果落在 `data/`，长表 CSV + JSON 双份
- HTML 写完后做一次 JS 语法自检（`node --check` 或等价）
- 每次改完报告必跑一次全量校验（标签平衡、锚点命中、链接不断链）
