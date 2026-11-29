from pathlib import Path
import re
s=Path('pdf_layout.txt').read_text(encoding='utf-8',errors='replace')
out=[]
for line in s.splitlines():
 try: line=line.encode('gb18030').decode('utf-8')
 except: pass
 out.append(line)
Path('pdf_recovered.txt').write_text('\n'.join(out),encoding='utf-8')
print('\n'.join(out[:220]))
