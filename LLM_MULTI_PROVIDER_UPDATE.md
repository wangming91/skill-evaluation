# LLM多供应商支持 - 更新说明

## 新增功能

Skill Evaluator现已支持多个LLM供应商，包括：

- ✅ **Anthropic Claude** - 高性能的Claude 3.5 Sonnet等模型
- ✅ **Zhipu AI (智谱AI)** - 性价比高的GLM-4系列模型

### 主要特性

1. **自动检测** - 根据环境变量自动选择可用的provider
2. **统一接口** - 所有provider使用相同的API
3. **成本控制** - 内置成本跟踪和月度限制
4. **灵活配置** - 支持环境变量、命令行参数和代码配置
5. **高度扩展** - 轻松添加新的LLM供应商

---

## 快速开始

### 1. 配置API密钥

```bash
# Anthropic Claude
export ANTHROPIC_API_KEY="your-api-key"

# Zhipu AI (智谱AI)
export ZHIPU_API_KEY="your-api-key"
```

### 2. 使用CLI

```bash
# 自动检测（推荐）
python3 skill_eval_cli.py evaluate my-skill --provider auto

# 指定provider
python3 skill_eval_cli.py evaluate my-skill --provider zhipu
```

### 3. 查看完整文档

详见 [LLM_PROVIDER_GUIDE.md](./LLM_PROVIDER_GUIDE.md)

---

## 架构设计

### 核心组件

```
core/llm/
├── __init__.py                    # 公共接口
├── llm_service.py                # LLM服务（统一接口）
├── llm_service_old.py            # 备份（旧版本）
├── providers/                    # Provider实现
│   ├── __init__.py
│   ├── base_provider.py          # 抽象基类
│   ├── anthropic_provider.py     # Anthropic实现
│   ├── zhipu_provider.py       # Zhipu AI实现
│   └── provider_factory.py      # Provider工厂
```

### 设计模式

- **抽象工厂模式** - ProviderFactory根据配置创建provider实例
- **策略模式** - BaseLLMProvider定义统一接口，各provider实现具体策略
- **依赖注入** - LLMService接收provider实例，不依赖具体实现

---

## 扩展新Provider

只需4步即可添加新的LLM供应商：

### 1. 创建Provider类

```python
# core/llm/providers/new_provider.py
from .base_provider import BaseLLMProvider, LLMConfig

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

### 2. 注册到__init__.py

```python
# core/llm/providers/__init__.py
from .new_provider import NewProvider

__all__ = [
    # ...
    'NewProvider'
]
```

### 3. 添加到工厂注册表

```python
# core/llm/providers/provider_factory.py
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

### 4. 更新依赖

```bash
# requirements.txt
new-provider-sdk>=1.0.0
```

就这么简单！无需修改LLMService或其他核心代码。

---

## 成本对比

### Anthropic Claude

| 模型 | 价格/1K tokens |
|------|----------------|
| claude-3-5-sonnet | $0.003 输入 / $0.015 输出 |
| claude-3-opus | $0.015 输入 / $0.075 输出 |
| claude-3-sonnet | $0.003 输入 / $0.015 输出 |
| claude-3-haiku | $0.00025 输入 / $0.00125 输出 |

### Zhipu AI (智谱AI)

| 模型 | 价格/1K tokens (RMB) |
|------|---------------------|
| glm-4 | ¥0.01 输入 / ¥0.01 输出 |
| glm-4-flash | ¥0.0001 输入 / ¥0.0001 输出 |
| glm-4-air | ¥0.001 输入 / ¥0.001 输出 |

**结论**：Zhipu AI性价比更高，适合大批量评估。

---

## 使用建议

### 选择Provider

- **高质量评估** → Anthropic Claude
- **大批量评估** → Zhipu AI GLM-4-Flash
- **长文本处理** → Zhipu AI GLM-4-Long

### 成本控制

```bash
# 设置月度成本限制
export LLM_MAX_MONTHLY_COST=50.0

# 查看使用统计
# （评估完成后自动输出）
```

### 性能优化

```bash
# 使用缓存节省成本
python3 skill_eval_cli.py evaluate my-skill --use-cache

# 并行评估加速
python3 skill_eval_cli.py batch skills/ --parallel
```

---

## 向后兼容性

✅ **完全兼容** - 现有代码无需修改

旧的调用方式仍然有效：

```python
from core.llm import LLMService

# 旧方式（自动检测）
service = LLMService(cache_manager=cache)

# 新方式（显式指定）
service = LLMService(cache_manager=cache, provider='zhipu')
```

---

## 测试

### 运行测试

```bash
# 测试Anthropic Provider
export ANTHROPIC_API_KEY="your-key"
python3 -c "
from core.llm import LLMService
service = LLMService(provider='anthropic')
info = service.get_provider_info()
print(info)
"

# 测试Zhipu Provider
export ZHIPU_API_KEY="your-key"
python3 -c "
from core.llm import LLMService
service = LLMService(provider='zhipu')
info = service.get_provider_info()
print(info)
"
```

---

## 故障排查

### 常见问题

1. **API密钥未设置**
   ```
   解决方案: export ANTHROPIC_API_KEY="your-key"
   ```

2. **Provider不可用**
   ```
   解决方案: python3 -c "from core.llm import ProviderFactory; print(ProviderFactory.list_providers())"
   ```

3. **达到成本限制**
   ```
   解决方案: export LLM_MAX_MONTHLY_COST=100.0
   ```

---

## 文档

详细使用指南：[LLM_PROVIDER_GUIDE.md](./LLM_PROVIDER_GUIDE.md)

---

## 更新日志

- ✅ 实现BaseLLMProvider抽象基类
- ✅ 实现AnthropicProvider
- ✅ 实现ZhipuProvider
- ✅ 实现ProviderFactory
- ✅ 重构LLMService支持多provider
- ✅ 更新CLI添加--provider选项
- ✅ 编写完整文档
- ✅ 添加成本跟踪和控制
- ✅ 实现自动provider检测

---

## 未来计划

- [ ] 添加OpenAI GPT-4支持
- [ ] 添加本地模型支持（Ollama）
- [ ] 添加provider性能基准测试
- [ ] 实现provider自动负载均衡
- [ ] 添加provider健康检查
