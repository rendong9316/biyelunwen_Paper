from pypdf import PdfReader
r=PdfReader('120L021513-刘思琪-特高频频段信号特征提取与分类方法研究.pdf')
for n in [31,38,39,40,45,46,50,51,55,56,57,59,60,63,64,65,66,67,68,69]:
 print('\n#### PDF PAGE',n,'####\n',r.pages[n-1].extract_text())
