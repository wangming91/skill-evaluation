# LLM多供应商支持使用指南

## 概述

Skill Evaluator现在支持多个LLM供应商，包括：
- **Anthropic Claude** - 高性能的Claude 3.5 Sonnet等模型
- **Zhipu AI (智谱AI)** - 性价比高的GLM-4系列模型

该架构具有良好的扩展性，未来可以轻松添加更多供应商。

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置API密钥

#### Anthropic Claude
```bash
export ANTHROPIC_API_KEY="your-anthropic-api-key"
```

#### Zhipu AI (智谱AI)
```bash
export ZHIPU_API_KEY="your-zhipu-api-key"
```

### 3. 使用CLI

```bash
# 自动检测可用的provider
python3 skill_eval_cli.py evaluate my-skill --provider auto

# 指定使用Anthropic
python3 skill_eval_cli.py evaluate my-skill --provider anthropic

# 指定使用Zhipu AI
python3 skill_eval_cli.py evaluate my-skill --provider zhipu
```

---

## Provider选择

### 方式1：自动检测（推荐）

当`--provider auto`时（默认），系统会自动检测可用的API密钥：

1. 优先级1：检查`LLM_PROVIDER`环境变量
2. 优先级2：自动检测可用的API密钥
3. 优先级3：默认使用Anthropic

```bash
# 设置首选provider
export LLM_PROVIDER=zhipu

# 现在会自动使用zhipu
python3 skill_eval_cli.py evaluate my-skill
```

### 方式2：显式指定

在命令行中明确指定provider：

```bash
# 使用Anthropic
python3 skill_eval_cli.py evaluate my-skill --provider anthropic

# 使用Zhipu AI
python3 skill_eval_cli.py evaluate my-skill --provider zhipu
```

---

## 配置选项

### 环境变量配置

所有provider都支持以下环境变量：

```bash
# 通用配置
export LLM_PROVIDER=anthropic           # 首选provider
export LLM_TEMPERATURE=0.3              # 温度参数
export LLM_MAX_TOKENS=1024              # 最大token数
export LLM_TIMEOUT=60                    # 超时时间（秒）
export LLM_MAX_RETRIES=3                # 最大重试次数
export LLM_RETRY_DELAY=1.0              # 初始重试延迟
export LLM_MAX_RETRY_DELAY=10.0         # 最大重试延迟
export LLM_RETRY_BACKOFF=2.0            # 重试退避倍数
export LLM_MAX_MONTHLY_COST=50.0         # 月度成本限制（美元）

# Anthropic专用
export ANTHROPIC_API_KEY=sk-xxx
export ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

# Zhipu AI专用
export ZHIPU_API_KEY=xxx
export ZHIPU_MODEL=glm-4
export ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

### 代码配置

```python
from core.llm import LLMService, ProviderFactory, create_provider

# 方式1：使用LLMService（推荐）
service = LLMService(
    cache_manager=cache,
    provider='anthropic',  # 或 'zhipu', 或 None（自动检测）
    model='claude-3-5-sonnet-20241022',
    temperature=0.3
)

# 方式2：使用ProviderFactory
provider = ProviderFactory.create(
    provider_name='zhipu',
    api_key='your-api-key',
    model='glm-4',
    temperature=0.3
)

# 方式3：从环境变量创建
provider = ProviderFactory.create_from_env(provider_name='anthropic')

# 方式4：使用便捷函数
provider = create_provider('zhipu', api_key='xxx', model='glm-4')
```

---

## 支持的模型

### Anthropic Claude

| 模型 | 输入 | 输出 | 价格/1K tokens |
|------|------|------|----------------|
| claude-3-5-sonnet-20241022 | 200K | 8K | $0.003 输入 / $0.015 输出 |
| claude-3-opus-20240229 | 200K | 4K | $0.015 输入 / $0.075 输出 |
| claude-3-sonnet-20240229 | 200K | 4K | $0.003 输入 / $0.015 输出 |
| claude-3-haiku-20240307 | 200K | 4K | $0.00025 输入 / $0.00125 输出 |

### Zhipu AI (智谱AI)

| 模型 | 输入 | 输出 | 价格/1K tokens (RMB) |
|------|------|------|---------------------|
| glm-4 | 128K | 8K | ¥0.01 输入 / ¥0.01 输出 |
| glm-4-plus | 128K | 8K | ¥0.05 输入 / ¥0.05 输出 |
| glm-4-air | 128K | 4K | ¥0.001 输入 / ¥0.001 输出 |
| glm-4-flash | 128K | 4K | ¥0.0001 输入 / ¥0.0001 输出 |
| glm-4-long | 1M | 4K | ¥0.0005 输入 / ¥0.0005 输出 |

**注意**：Zhipu AI的价格以人民币计算，系统会自动转换为美元进行成本跟踪。

---

## 成本控制

### 月度成本限制

系统会跟踪每个provider的月度成本，并在达到限制时停止调用：

```bash
export LLM_MAX_MONTHLY_COST=50.0
```

当成本达到80%限制时会显示警告：
```
WARNING: Approaching cost limit. $10.00 remaining this month
```

当达到限制时会停止评估：
```
ERROR: Monthly LLM cost limit reached: $50.00
```

### 查看使用统计

```bash
# 在评估完成后，LLMService会输出使用统计
# Total calls: 10
# Successful: 9
# Failed: 1
# Total tokens: 25,000
# Total cost: $0.75
# Current monthly cost: $0.75
```

---

## 高级功能

### 动态切换Provider

```python
from core.llm import LLMService

service = LLMService(provider='anthropic')

# 切换到Zhipu AI
service.switch_provider('zhipu', model='glm-4')

# 获取当前provider信息
info = service.get_provider_info()
print(info)
```

### 获取Provider信息

```python
from core.llm import ProviderFactory

# 列出所有可用的providers
providers = ProviderFactory.list_providers()
print(providers)  # ['anthropic', 'zhipu']

# 获取特定provider的信息
info = ProviderFactory.get_provider_info('anthropic')
print(info)
```

### 自定义配置

```python
from core.llm import LLMService

service = LLMService(
    cache_manager=cache,
    provider='anthropic',
    model='claude-3-5-sonnet-20241022',
    temperature=0.5,
    max_tokens=2048,
    timeout=120,
    max_retries=5,
    retry_delay=2.0,
    max_retry_delay=30.0
)
```

---

## 扩展性架构

### 添加新的Provider

要添加新的LLM供应商，只需：

1. **创建Provider类**

```python
from core.llm.providers.base_provider import BaseLLMProvider, LLMConfig

class NewProvider(BaseLLMProvider):
    def _validate_config(self):
        # 验证配置
        pass

    def _initialize_client(self):
        # 初始化客户端
        pass

    def call_api(self, prompt: str, **kwargs):
        # 调用API
        pass

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # 计算成本
        pass

    def get_model_info(self) -> Dict[str, Any]:
        # 返回模型信息
        pass
```

2. **注册Provider**

```python
# 在core/llm/providers/__init__.py中
from .new_provider import NewProvider
```

3. **添加到工厂注册表**

```python
# 在core/llm/providers/provider_factory.py中
PROVIDER_REGISTRY = {
    # ...
    'new_provider': {
        'class': NewProvider,
        'env_key': 'NEW_PROVIDER_API_KEY',
        'default_model': 'model-name',
        'name': 'New Provider Name'
    }
}
```

4. **更新依赖**

在`requirements.txt`中添加新provider需要的依赖。

就这么简单！无需修改LLMService或其他核心代码。

---

## 最佳实践

### 1. 选择合适的Provider

- **高精度任务**：使用Anthropic Claude（质量最高）
- **大批量评估**：使用Zhipu AI GLM-4-Flash（速度快、成本低）
- **长文本处理**：使用Zhipu AI GLM-4-Long（支持1M tokens）

### 2. 配置缓存

```bash
# 使用缓存可以节省成本
python3 skill_eval_cli.py evaluate my-skill --use-cache

# 清除缓存重新评估
python3 skill_eval_cli.py evaluate my-skill --no-cache
```

### 3. 合理设置成本限制

根据预算设置合理的月度成本限制：

```bash
# 开发环境
export LLM_MAX_MONTHLY_COST=10.0

# 生产环境
export LLM_MAX_MONTHLY_COST=50.0

# 大规模评估
export LLM_MAX_MONTHLY_COST=200.0
```

### 4. 监控使用情况

定期检查使用报告：

```python
service = LLMService()
# ... 执行评估 ...
report = service.get_usage_report()
print(report)
```

---

## 故障排查

### 问题1：无法连接到API

**症状**：
```
LLM API error: Connection timeout
```

**解决方案**：
```bash
# 检查网络连接
ping api.anthropic.com
# 或
ping open.bigmodel.cn

# 增加超时时间
export LLM_TIMEOUT=120
```

### 问题2：API密钥无效

**症状**：
```
ERROR: API key is required
```

**解决方案**：
```bash
# 确认环境变量已设置
echo $ANTHROPIC_API_KEY
# 或
echo $ZHIPU_API_KEY

# 在~/.bashrc或~/.zshrc中添加
export ANTHROPIC_API_KEY="your-key"
```

### 问题3：达到成本限制

**症状**：
```
ERROR: Monthly LLM cost limit reached: $50.00
```

**解决方案**：
```bash
# 临时增加限制
export LLM_MAX_MONTHLY_COST=100.0

# 或重置月度成本（需要修改代码或数据库）
```

### 问题4：Provider不可用

**症状**：
```
ValueError: Unknown provider: xyz
```

**解决方案**：
```bash
# 列出可用的providers
python3 -c "from core.llm import ProviderFactory; print(ProviderFactory.list_providers())"

# 使用正确的provider名称
python3 skill_eval_cli.py evaluate my-skill --provider anthropic
```

---

## 实际使用示例

### 示例1：使用Zhipu AI评估单个skill

```bash
# 设置API密钥
export ZHIPU_API_KEY="your-zhipu-api-key"

# 评估skill
python3 skill_eval_cli.py evaluate \
  /path/to/skill \
  --provider zhipu \
  --format markdown \
  --output report.md
```

### 示例2：批量评估并自动选择provider

```bash
# 设置多个API密钥
export ANTHROPIC_API_KEY="sk-xxx"
export ZHIPU_API_KEY="xxx"

# 批量评估（自动选择可用的provider）
python3 skill_eval_cli.py batch \
  /path/to/skills/ \
  --provider auto \
  --format markdown \
  --output batch_report.md
```

### 示例3：对比不同provider的结果

```bash
# 使用Anthropic评估
python3 skill_eval_cli.py evaluate my-skill \
  --provider anthropic \
  --output anthropic_report.md

# 使用Zhipu AI评估
python3 skill_eval_cli.py evaluate my-skill \
  --provider zhipu \
  --output zhipu_report.md

# 对比结果
diff anthropic_report.md zhipu_report.md
```

---

## 总结

- ✅ **易于使用**：自动检测或显式指定provider
- ✅ **高度扩展**：轻松添加新的LLM供应商
- ✅ **成本控制**：内置成本跟踪和限制
- ✅ **灵活配置**：支持多种配置方式
- ✅ **统一接口**：所有provider使用相同的API

开始使用多provider支持，提升评估效率！
