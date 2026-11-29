from pathlib import Path
import re
s=Path('论文全文.md').read_text(encoding='utf-8')
print('image links')
for m in re.finditer(r'!\[(.*?)\]\((.*?)\)',s):
 print(m.group(2),Path(m.group(2)).exists())
print('bibliography lines')
for i,l in enumerate(s.splitlines(),1):
 if re.search('参考文献|bibliography|^\[\d+\]|^\[@|^#',l): print(i,l[:150])
print('Counts images',len(re.findall(r'!\[',s)),'tables',len(re.findall(r'\{#tbl:',s)),'equations',len(re.findall(r'\{#eq:',s)))
