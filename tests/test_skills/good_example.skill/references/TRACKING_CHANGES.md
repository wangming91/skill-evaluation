# 处理跟踪更改

Document跟踪更改（tracked changes）功能允许你查看文档的修订历史和更改记录。

## 启用跟踪

在创建或打开文档时启用跟踪：

```python
from docx import Document

doc = Document()
doc.track_revisions = True  # 启用跟踪
```

## 查看更改

访问文档的更改历史：

```python
for revision in doc.revisions:
    print(f"Revision {revision.id}: {revision.author} - {revision.timestamp}")
    print(revision.changes)
```

## 接受/拒绝更改

审阅者可以接受或拒绝更改：

```python
revision.accept_changes()   # 接受更改
revision.reject_changes()   # 拒绝更改
```
