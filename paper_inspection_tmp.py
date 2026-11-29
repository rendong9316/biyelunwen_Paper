from pathlib import Path
import re
for fn in ['论文全文.md','pdf_layout.txt']:
 s=Path(fn).read_text(encoding='utf-8',errors='replace')
 print('\nFILE',fn,'chars',len(s),'formfeed',s.count('\f'))
 print('HEADINGS')
 for m in re.finditer(r'(?m)^(#{1,3})\s+(.+)$',s): print(m.group(1),m.group(2)[:120])
 print('chapter patterns')
 for line in s.splitlines():
  if re.match(r'^\s*(第[一二三四五六七八九十百0-9]+章|[0-9]+(\.[0-9]+)+\s+)',line): print(line[:150])
 print('numbers',re.findall(r'(?<!\d)(?:\d+\.\d+%?|\d+%)(?!\d)',s)[:100])
