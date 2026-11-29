from pathlib import Path
import re
s=Path('论文全文.md').read_text(encoding='utf-8')
for term in ['创新','参考文献','数据来源','半实物','局限','适用边界','RMSE','p=','蒙特卡洛','数量','条','贡献']:
 print('\n###',term)
 hits=[m.start() for m in re.finditer(re.escape(term),s)]
 print('hits',len(hits))
 for p in hits[:6]: print(s[max(0,p-200):p+500].replace('\n',' ')[:700])
