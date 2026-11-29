from pathlib import Path
import re
s=Path('论文全文.md').read_text(encoding='utf-8')
start=s.index('# 第2章'); end=s.index('# 第4章')
print(s[start:end])
