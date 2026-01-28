# Skill Evaluator - 使用指南

## 快速开始

### 方式一：使用CLI工具

#### 评估单个技能
```bash
# 基本评估
python3 skill_eval_cli.py evaluate path/to/skill --no-llm --format table

# 完整评估（包含LLM）
export ANTHROPIC_API_KEY="your-api-key"
python3 skill_eval_cli.py evaluate path/to/skill --format markdown
```

#### 批量评估
```bash
# 评估目录下所有技能
python3 skill_eval_cli.py batch path/to/skills/directory --no-llm --format markdown
```

#### 对比两个技能
```bash
python3 skill_eval_cli.py compare path/to/skill1 path/to/skill2 --format table --no-llm
```

#### 自动修复问题
```bash
# 预览修复（不实际修改）
python3 skill_eval_cli.py fix path/to/skill --dry-run

# 实际修复
python3 skill_eval_cli.py fix path/to/skill
```

#### 查看评估历史
```bash
python3 skill_eval_cli.py history path/to/skill --show-trend
```

### 方式二：使用Web界面

#### 启动Web界面
```bash
# 方法1：直接运行
cd web
streamlit run app.py

# 方法2：指定端口
streamlit run app.py --server.port 8501

# 方法3：后台运行（Linux/Mac）
nohup streamlit run app.py --server.port 8501 > streamlit.log 2>&1 &

# 方法4：使用screen（Linux）
screen -S skill-eval streamlit run app.py --server.port 8501
```

#### 访问Web界面
启动后，在浏览器中打开：http://localhost:8501

**Web界面功能**：
- 📊 单个技能评估
- 📋 批量评估
- 📈 历史追踪和趋势分析
- ⚖️ 技能对比
- 🔧 配置选项

## 新增功能说明

### 1. LLM重试机制和成本控制
**功能说明**：
- 自动重试失败的LLM调用（最多3次）
- 指数退避重试策略
- 详细的LLM使用统计
- 月度成本控制和预警

**使用方式**：
```python
from core.llm.llm_service import LLMService
from core.cache.cache_manager import CacheManager

cache = CacheManager()
llm = LLMService(cache_manager=cache)

# 执行评估（自动重试）
result = llm.evaluate(prompt, skill_context)

# 查看使用统计
stats = llm.get_usage_report()
print(f"总调用次数: {stats['total_calls']}")
print(f"成功率: {stats['success_rate']:.1f}%")
print(f"总token使用: {stats['total_tokens']}")
print(f"总成本: ${stats['total_cost']:.2f}")
```

### 2. 优化的评分公式
**功能说明**：
- 使用配置中的score_impact作为权重
- 通过率奖励机制（全部通过+20%）
- 更准确的评分结果

**配置方式**：
```yaml
# config/rules.yaml
dimensions:
  content_quality:
    weight: 0.25  # 维度权重
    rules:
      - id: CONCISENESS
        score_impact: 100  # 规则影响力
        type: llm_assisted
```

### 3. 智能缓存失效策略
**功能说明**：
- 基于SKILL.md文件内容的MD5哈希
- 文件修改后自动失效相关缓存
- 支持手动清除特定技能的缓存

**新增API**：
```python
from core.cache.cache_manager import CacheManager

cache = CacheManager()

# 基于文件哈希的缓存键
cache_key = cache.generate_cache_key_with_hash(
    "llm:evaluate",
    skill_path,
    context
)

# 失效特定技能的所有缓存
cache.invalidate_skill_cache(skill_path)

# 获取缓存统计
stats = cache.get_cache_stats()
print(f"LLM缓存: {stats['llm_cache_count']} 项")
print(f"评估缓存: {stats['eval_cache_count']} 项")
print(f"总大小: {stats['total_size_mb']:.2f} MB")
```

### 4. 配置管理系统
**功能说明**：
- YAML配置文件支持
- 全局和项目级配置
- 维度和规则级别的控制
- 配置验证和重置

**配置文件位置**：
- 全局配置：`~/.skill-eval/config.yaml`
- 项目配置：`<project>/.skill-eval.yaml`

**使用方式**：
```bash
# 查看当前配置
python3 -m core.config_manager

# 验证配置
python3 -m core.config_manager validate

# 重置为默认配置
python3 -m core.config_manager reset
```

**配置示例**：
```yaml
default_format: table
cache_enabled: true
cache_ttl: 86400  # 24小时
llm_enabled: true
llm_model: claude-3-5-sonnet-20241022
llm_temperature: 0.3

cost:
  max_monthly_cost: 50.0
  warn_threshold_percent: 80.0
```

### 5. Streamlit Web界面
**功能说明**：
- 可视化评估结果
- 历史趋势图表
- 技能对比分析
- 配置界面

**页面导航**：
1. 📊 单个评估
2. 📋 批量评估
3. 📈 历史追踪
4. ⚖️ 技能对比

**启动方式**：
```bash
cd web
streamlit run app.py
```

## 高级功能

### 批量处理优化

**并行规则执行**：
```bash
# 启用并行规则执行
python3 skill_eval_cli.py evaluate path/to/skill --parallel -j 4
```

### 历史追踪

**功能说明**：
- 保存每次评估结果
- 计算质量趋势
- 对比不同版本

**使用方式**：
```python
from core.history_tracker import HistoryTracker

tracker = HistoryTracker()

# 保存评估
tracker.save_evaluation(skill_path, result)

# 查看历史
history = tracker.get_history(skill_name)

# 趋势分析
trend = tracker.get_trend(skill_name)
print(f"趋势: {trend['trend']}")
print(f"改进: {trend['improvement']:.1f}")
```

### 自动修复

**功能说明**：
- YAML格式自动修复
- 目录结构自动创建
- 资源引用自动添加
- 修复验证和回滚

**使用方式**：
```python
from core.auto_fixer import AutoFixer

fixer = AutoFixer(dry_run=False)
fix_results = fixer.fix_skill(skill_path, issues)

# 查看修复结果
print(f"已修复: {len(fix_results['fixed'])} 个问题")
print(f"跳过: {len(fix_results['skipped'])} 个问题")
```

## 故障排除

### LLM API错误

**错误**: `ValueError: ANTHROPIC_API_KEY environment variable not set`

**解决方式**：
```bash
# 方法1：设置环境变量
export ANTHROPIC_API_KEY="sk-ant-api03-..."

# 方法2：在.env文件中设置
echo "ANTHROPIC_API_KEY=sk-ant-api03-..." > .env
source .env

# 方法3：禁用LLM评估
python3 skill_eval_cli.py evaluate path/to/skill --no-llm
```

### 导入错误

**错误**: `ModuleNotFoundError: No module named 'anthropic'`

**解决方式**：
```bash
# 安装依赖
pip install -r requirements.txt

# 或单独安装
pip install anthropic
```

### Streamlit启动失败

**错误**: 端口被占用

**解决方式**：
```bash
# 查找占用端口的进程
lsof -i :8501

# 杀死进程
kill -9 $(lsof -ti:8501)

# 使用其他端口
streamlit run app.py --server.port 8502
```

### 缓存问题

**错误**: 评估结果未更新

**解决方式**：
```bash
# 方法1：清除缓存
python3 -m core.cache.cache_manager clear

# 方法2：禁用缓存
python3 skill_eval_cli.py evaluate path/to/skill --no-cache

# 方法3：手动失效
python3 -c "
from core.cache.cache_manager import CacheManager
cache = CacheManager()
cache.invalidate_skill_cache('path/to/skill')
"
```

## 最佳实践

### 1. 评估工作流

```bash
# 1. 快速评估（无LLM）
python3 skill_eval_cli.py evaluate . --no-llm --format table

# 2. 查看问题
# 从输出中识别需要改进的地方

# 3. 修复问题
python3 skill_eval_cli.py fix . --interactive

# 4. 重新评估
python3 skill_eval_cli.py evaluate . --no-llm

# 5. 完整评估（有LLM）
export ANTHROPIC_API_KEY="your-key"
python3 skill_eval_cli.py evaluate . --format markdown
```

### 2. 成本优化

```bash
# 使用--no-llm快速迭代
# 只在最终评估时启用LLM

# 批量评估时启用缓存
python3 skill_eval_cli.py batch . --cache

# 定期清理缓存
python3 -m core.cache.cache_manager clear
```

### 3. 配置管理

```bash
# 创建团队标准配置
cat > .skill-eval/config.yaml <<EOF
default_format: table
cache_enabled: true
llm_enabled: false  # 默认禁用，需要时手动启用
dimensions:
  content_quality:
    enabled: true
    weight: 0.25
EOF

# 项目可以覆盖标准配置
echo "llm_enabled: true" > .skill-eval.yaml
```

## 开发者指南

### 添加自定义规则

```python
# 1. 在core/rules/下创建新规则文件
# custom_rule.py

from core.rules.base_rule import BaseRule, RuleResult
from pathlib import Path
import time

class CustomRule(BaseRule):
    def __init__(self, config):
        super().__init__(config)
        self.rule_id = config.get("id", "CUSTOM_RULE")
        self.rule_name = config.get("name", "Custom Rule")
        self.severity = config.get("severity", "medium")

    def evaluate(self, skill_path: str, context: dict) -> RuleResult:
        start_time = time.time()

        # 实现你的检查逻辑
        skill_md = Path(skill_path) / "SKILL.md"
        if skill_md.exists():
            content = skill_md.read_text()
            passed = "your-criteria" in content
            return RuleResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                passed=passed,
                score=100 if passed else 0,
                severity=self.severity,
                issues=[] if passed else ["Criteria not met"],
                suggestions=["Add your-criteria"] if passed else [],
                evidence={"checked": True},
                execution_time=time.time() - start_time,
                rule_type="rule_based"
            )

        return RuleResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=False,
            score=0,
            severity=self.severity,
            issues=["SKILL.md not found"],
            suggestions=["Create SKILL.md file"],
            evidence={},
            execution_time=time.time() - start_time,
            rule_type="rule_based"
        )

# 2. 在core/rules/__init__.py中注册
from core.rules.custom_rule import CustomRule
```

### 集成到其他工具

#### GitHub Actions

```yaml
# .github/workflows/skill-eval.yml
name: Skill Quality Check

on:
  pull_request:
    paths:
      - '**/SKILL.md'

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run evaluation
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          pip install -e .
          skill-eval evaluate . --format json --no-llm

      - name: Check quality gate
        run: |
          SCORE=$(python -c "import json; print(json.load(open('result.json'))['total_score'])")
          if [ $SCORE -lt 70 ]; then
            echo "::error::Quality gate failed: $SCORE < 70"
            exit 1
          fi

      - name: Comment on PR
        uses: actions/github-script@v6
        with:
          script: |
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: '## Skill Quality Check Results\n\n' + result
            })
```

#### Pre-commit Hook

```bash
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: skill-eval
        name: Skill Quality Check
        entry: skill-eval evaluate SKILL.md --no-llm --format table
        language: system
        always_run: true
```

## 版本信息

**当前版本**: 0.1.0-alpha
**发布日期**: 2026-01-27

## 贡献指南

欢迎贡献！请遵循以下流程：

1. Fork项目
2. 创建功能分支：`git checkout -b feature/your-feature`
3. 提交更改
4. 推送到分支：`git push origin feature/your-feature`
5. 创建Pull Request

## 支持

- 📧 文档：查看`references/`目录
- 🐛 问题：提交GitHub Issues
- 💬 讨论：加入GitHub Discussions

## 许可证

MIT License - 详见LICENSE文件
