---
name: docx-processing
description: Word文档处理和编辑，支持创建、修改、跟踪更改和添加评论。用于专业文档场景：(1) 创建新的Word文档 (2) 修改或编辑现有文档内容 (3) 处理跟踪更改 (4) 添加评论和批注 (5) 提取文档中的文本内容 (6) 处理文档格式和样式
---

# Docx Processing

处理Microsoft Word (.docx) 文档的专业工具。

## 快速开始

### 创建新文档

使用python-docx创建新文档：

```python
from docx import Document

doc = Document()
doc.add_heading('Document Title', level=0)
doc.add_paragraph('This is the first paragraph.')

doc.save('document.docx')
```

### 修改文档

打开并修改现有文档：

```python
from docx import Document

doc = Document('existing.docx')
doc.add_paragraph('New paragraph added.')
doc.save('existing.docx')
```

## 高级功能

### 跟踪更改

处理文档的跟踪更改功能，详见 [TRACKING_CHANGES.md](references/TRACKING_CHANGES.md)

### 添加评论

在文档中添加评论和批注，详见 [COMMENTS.md](references/COMMENTS.md)

### 提取文本

提取文档中的所有文本内容：

```python
from docx import Document

doc = Document('file.docx')
text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
```

## 更多信息

- API参考：[DOCX_API.md](references/DOCX_API.md)
- 使用示例：[EXAMPLES.md](references/EXAMPLES.md)
- 高级主题：[ADVANCED_TOPICS.md](references/ADVANCED_TOPICS.md)
