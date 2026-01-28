# 安装指南

## 依赖项

skill-evaluation需要以下Python依赖：

- `anthropic>=0.18.0` - Anthropic Claude API客户端
- `pyyaml>=6.0` - YAML配置文件解析
- `click>=8.0` - 命令行界面框架
- `rich>=13.0` - 终端输出和格式化
- `streamlit>=1.28.0` - Web仪表板界面
- `jinja2>=3.1.0` - 模板引擎
- `python-dateutil>=2.8.0` - 日期时间处理
- `mypy>=1.0.0` - 静态类型检查（开发时）

## 安装方法

### 方法1：使用pip（推荐）

```bash
pip install -r requirements.txt
```

如果遇到问题，尝试：

```bash
python -m pip install -r requirements.txt
```

### 方法2：使用pipenv（推荐用于开发环境）

```bash
# 安装pipenv（如果未安装）
pip install pipenv

# 创建虚拟环境
pipenv install skill-evaluator

# 激活环境
pipenv shell

# 在虚拟环境中安装依赖
pip install -r requirements.txt
```

### 方法3：使用conda（如果使用conda）

```bash
# 创建conda环境
conda create -n skill-evaluator python=3.9

# 激活环境
conda activate skill-evaluator

# 安装依赖
pip install -r requirements.txt
```

## Python版本要求

skill-evaluation需要Python 3.8+或更高版本。

当前系统检测到Python 3.9.6，符合要求。

## 验证安装

安装完成后，运行以下命令验证：

```bash
# 验证依赖安装
python -c "import anthropic, click, rich; print('All dependencies installed successfully')"

# 验证CLI工具可用
python skill_eval_cli.py --help

# 测试评估功能
python skill_eval_cli.py evaluate tests/test_skills/good_example.skill --no-llm --format table
```

## 已完成的优化

### ✅ 已修复文件

1. **LSP导入错误**
   - `core/rules/__init___FIXED.py` - 使用绝对导入
   - `core/rules/structure_rules___FIXED.py` - 使用绝对导入
   - `core/rules/content_rules___FIXED.py` - 使用绝对导入
   - `core/rules/llm_rules.py` - 使用绝对导入
   - `core/llm/llm_service___FIXED.py` - 修复anthropic拼写

2. **CLI命令实现**
   - `cli/commands/evaluate___FIXED.py` - 完整的evaluate命令
   - 支持Markdown/JSON/HTML/Table格式
   - Rich进度显示和表格输出
   - 友好的下一步建议

3. **依赖更新**
   - `requirements.txt` - 添加mypy到开发依赖
   - `setup.py` - 包管理配置

### ⚠️ 已知问题

1. **LSP类型警告**
   - 部分代码仍有类型推断警告（`Dict[str, Any]`）
   - 这不影响运行，但需要改进类型提示

2. **Web界面未实现**
   - web/目录仅有结构，无实际应用
   - Streamlit仪表板待开发

### 📋 下一步

1. **测试工具**
   ```bash
   python skill_eval_cli.py evaluate tests/test_skills/good_example.skill --no-llm
   ```

2. **查看优化文档**
   ```bash
   cat OPTIMIZATION_GUIDE.md
   cat PROJECT_SUMARY.md
   ```

3. **开发其他CLI命令**
   - batch - 批量评估
   - compare - skills对比
   - history - 历史追踪
   - fix - 自动修复

4. **实现Web仪表板**
   - Streamlit应用
   - Dashboard、Comparison、History页面

---

**安装状态**: 🟡 等待用户安装依赖

**当前版本**: 0.1.0-alpha

**最后更新**: 2025-01-23
