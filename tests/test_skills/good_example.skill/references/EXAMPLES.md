# 使用示例

## 完整工作流：创建编辑文档

```python
from docx import Document

# 1. 创建文档
doc = Document()

# 2. 添加标题和内容
doc.add_heading('Project Proposal', level=0)
doc.add_paragraph('Executive Summary')
doc.add_paragraph('This document outlines...')

# 3. 添加表格
table = doc.add_table(rows=4, cols=2)
table.rows[0].cells[0].text = 'Item'
table.rows[0].cells[1].text = 'Cost'

# 4. 保存
doc.save('proposal.docx')
```

## 批量处理文档

```python
import os
from docx import Document

for filename in os.listdir('input_docs'):
    doc = Document(f'input_docs/{filename}')
    
    # 处理每个文档
    doc.add_paragraph('Additional text')
    
    doc.save(f'processed/{filename}')
```

## 模板使用

```python
from docx import Document

doc = Document('template.docx')  # 从模板创建

doc.add_paragraph('Custom content')
doc.save('from_template.docx')
```
