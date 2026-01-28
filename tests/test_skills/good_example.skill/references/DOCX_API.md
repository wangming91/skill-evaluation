# Docx API 参考

完整的python-docx库API参考。

## Document类

```python
from docx import Document

# 创建新文档
doc = Document()

# 打开现有文档
doc = Document('existing.docx')
```

## 添加内容

### 标题
```python
doc.add_heading('Title', level=0)  # H1
doc.add_heading('Subtitle', level=1)  # H2
```

### 段落
```python
doc.add_paragraph('Normal paragraph text')
```

### 表格
```python
table = doc.add_table(rows=3, cols=3)
for row in table.rows:
    row.cells[0].text = 'Cell 1'
```

## 保存

```python
doc.save('output.docx')
```

更多API详情：https://python-docx.readthedocs.io/
