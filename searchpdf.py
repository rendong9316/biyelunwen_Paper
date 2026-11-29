from pathlib import Path
import re
s=Path('pdf_recovered.txt').read_text(encoding='utf-8')
terms=['准确率','分类结果','实测信号','结论','创新性成果','参考文献','训练','测试集','混淆矩阵','SVM','CNN','C-LSTM','决策树','信噪比','迁移']
for term in terms:
 print('\n###',term)
 hits=[m.start() for m in re.finditer(term,s)]
 print('hits',len(hits))
 for p in hits[:8]: print(s[max(0,p-250):p+500].replace('\n',' ')[:800])
