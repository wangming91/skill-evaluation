---
name: skill-evaluator
description: 评估Skills质量并提供优化建议的自动化工具。对已存在skills进行打分评估（6个维度：结构完整性、元数据质量、内容质量、资源组织、实用性、可维护性），并生成详细的优化建议。支持单个评估、批量评估、对比分析、历史追踪、自动修复和Web仪表板可视化。使用当需要：1) 评估新创建的skill质量；2) 批量审查skills集合；3) 对比不同版本skills；4) 生成skill质量报告和改进建议；5) 在CI/CD中进行质量门禁检查。
---

# Skill Evaluator

自动化Skill质量评估工具，提供准确而客观的评分和优化建议。

## 功能特性

- **多维度评估**：6个评分维度（结构完整性、元数据质量、内容质量、资源组织、实用性、可维护性）
- **LLM辅助评分**：结合规则检查和LLM语义分析，提供更准确的评估
- **对比分析**：对比两个skills或追踪单个skill的历史趋势
- **自动修复**：自动修复常见格式和结构问题
- **Web仪表板**：可视化展示评估结果和趋势
- **CI/CD集成**：开箱即用的GitHub Actions和GitLab CI集成
- **三种预设模式**：Strict（严格）、Standard（标准）、Lenient（宽松）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 初始化配置

```bash
skill-eval init
```

运行交互式配置向导，设置评估模式、LLM API密钥等。

### 评估单个Skill

```bash
skill-eval skill evaluate path/to/skill
```

### 批量评估

```bash
skill-eval skill evaluate --all
```

### 启动Web仪表板

```bash
skill-eval dashboard
```

## 命令参考

### 核心命令

```bash
# 评估
skill-eval skill evaluate <path>          # 评估单个skill
skill-eval skill evaluate --all           # 批量评估
skill-eval skill evaluate --pattern "pdf*" # 模式匹配

# 对比
skill-eval skill compare skill1 skill2     # 对比两个skills
skill-eval skill compare --baseline main   # 与基准对比
skill-eval skill compare --trend           # 查看趋势对比

# 历史
skill-eval skill history <path>            # 查看skill历史
skill-eval skill history --all --chart     # 所有skills历史图表

# 修复
skill-eval skill fix <path>               # 自动修复
skill-eval skill fix --interactive       # 交互式修复
skill-eval skill fix --dry-run           # 预览修复

# Web
skill-eval dashboard                     # 启动Web界面
skill-eval dashboard --port 8080        # 指定端口

# 配置
skill-eval init                          # 初始化向导
skill-eval config show                    # 显示配置
skill-eval config set strict.mode true    # 设置配置

# 报告
skill-eval report generate <path>          # 生成报告
skill-eval report --format html --open    # HTML格式并打开
```

## 评估维度

### 1. 结构完整性 (20%)
- SKILL.md文件存在且格式正确
- YAML frontmatter包含必需字段（name, description）
- 目录结构符合规范

### 2. 元数据质量 (15%)
- description清晰说明skill功能
- 包含明确的触发条件
- 描述准确且易于理解

### 3. 内容质量 (25%)
- 遵循"Concise is Key"原则
- 使用渐进式披露设计
- 使用imperative形式指令
- 内容长度控制在合理范围内

### 4. 资源组织 (15%)
- scripts/、references/、assets/目录使用合理
- 资源确实需要且被正确引用
- 避免内容重复

### 5. 实用性 (15%)
- 解决实际重复出现的问题
- 流程指导有效且可执行
- 显著减少重复工作

### 6. 可维护性 (10%)
- 代码质量高（如果有scripts）
- 依赖关系清晰
- 错误处理完善

## 评分标准

| 分数范围 | 等级 | 说明 |
|---------|------|------|
| 90-100 | A+ | 优秀，可作为最佳实践示例 |
| 85-89 | A | 非常好，只需微调 |
| 80-84 | A- | 良好，有少量改进空间 |
| 75-79 | B+ | 较好，需要一些改进 |
| 70-74 | B | 中等，需要多方面改进 |
| 65-69 | B- | 及格，需要显著改进 |
| 60-64 | C+ | 接近及格，需要大量改进 |
| 55-59 | C | 不及格，需要重构 |
| 50-54 | D | 严重不足，需要完全重写 |
| 0-49 | F | 完全失败 |

## 配置模式

### Strict Mode（严格模式）
- 适用于生产环境skills
- 总分要求：85+
- 不允许critical级别问题
- 高标准质量要求

### Standard Mode（标准模式，默认）
- 适用于大多数情况
- 总分要求：70+
- 平衡准确性和可接受度

### L enient Mode（宽松模式）
- 适用于开发阶段
- 总分要求：50+
- 允许更多问题，快速迭代

## 输出格式

支持多种输出格式：

```bash
# Markdown（默认）
skill-eval skill evaluate <path>

# JSON
skill-eval skill evaluate <path> --format json

# HTML
skill-eval skill evaluate <path> --format html

# 表格
skill-eval skill evaluate <path> --format table
```

## 缓存机制

工具使用多级缓存优化性能：

1. **LLM响应缓存**：基于prompt和稳定上下文hash
2. **规则结果缓存**：基于规则ID和skill hash
3. **完整评估缓存**：基于skill文件hash

```bash
# 禁用缓存
skill-eval skill evaluate <path> --no-cache

# 清除缓存
skill-eval cache clear
```

## LLM配置

支持使用Anthropic Claude进行辅助评分：

```bash
# 配置API密钥
skill-eval config set llm.api_key your-api-key
skill-eval config set llm.model claude-3-5-sonnet-20241022

# 禁用LLM（仅规则评估）
skill-eval skill evaluate <path> --no-llm
```

## 成本优化

LLM调用成本优化策略：

- 智能缓存：相同prompt和上下文复用结果
- 批量评估：合并相似请求减少调用
- 灵活模式：根据场景选择是否使用LLM

预计节省：60-80% LLM调用成本

## CI/CD集成

### GitHub Actions

```yaml
name: Skill Quality Check

on:
  pull_request:
    paths:
      - '.opencode/skills/**'

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: |
          skill-eval skill evaluate .opencode/skills/ \
            --preset standard \
            --output results.json
      - name: Quality Gate
        run: |
          SCORE=$(python -c "import json; print(json.load(open('results.json'))['total_score'])")
          if [ $SCORE -lt 70 ]; then
            echo "Quality gate failed: $SCORE/100"
            exit 1
          fi
```

完整集成模板参见 `integrations/github_actions/skill-eval.yml`

## Web仪表板

启动Web界面查看可视化结果：

```bash
skill-eval dashboard
```

功能包括：
- 质量仪表板：概览所有skills状态
- 对比工具：对比不同skills
- 历史趋势：追踪质量改进
- 报告浏览：查看详细评估报告

## 故障排除

### 常见问题

**Q: LLM调用失败怎么办？**
A: 使用 `--no-llm` 选项跳过LLM评估，或检查API密钥配置

**Q: 评估速度慢？**
A: 使用 `--parallel` 启用并行评估，或启用缓存

**Q: 想修改评分权重？**
A: 编辑 `config/presets/*.yaml` 文件，或创建自定义预设

### 错误消息

所有错误消息都包含：
- 错误描述
- 可能的原因
- 具体的解决步骤

## 参考资源

- 评估标准：`references/evaluation_criteria.md`
- 最佳实践：`references/best_practices.md`
- LLM提示词：`config/prompts.yaml`
- 配置示例：`config/presets/`

## 贡献

欢迎提交问题和改进建议！

## 许可证

MIT License
