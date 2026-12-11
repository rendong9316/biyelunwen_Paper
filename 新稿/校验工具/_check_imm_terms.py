"""核查 IMM 术语修订的受保护内容及修改范围；不替代人工语义审查。

运行：python 校验工具/_check_imm_terms.py
默认与本轮修订前的 Git 基线比较，也可用 --baseline 指定其他基线。
"""
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
import argparse
import re
import subprocess

BASE = Path(__file__).resolve().parents[1]
BASELINE = "0bbe1662dbd060cb43fce6f22ba57f5fa9822071"
ALLOWED_SECTIONS = {
    "1.2.3", "1.2.6", "1.3.1", "1.3.2", "4.1", "4.2.1", "4.3",
    "4.3.1", "4.3.2", "4.4.1", "4.4.2", "4.5", "5.1", "5.6.1",
    "6.2", "7.2",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=BASE).decode("utf-8")


def section_lines(lines):
    current = "前置内容"
    result = []
    for line in lines:
        heading = re.match(r"^#{2,4} (\d+(?:\.\d+)+) ", line)
        if heading:
            current = heading.group(1)
        elif line.startswith("# "):
            current = line[2:]
        result.append(current)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default=BASELINE)
    args = parser.parse_args()
    repo = Path(git("rev-parse", "--show-toplevel").strip())
    relative = (BASE / "论文全文.md").relative_to(repo).as_posix()
    before = git("show", f"{args.baseline}:{relative}")
    after = (BASE / "论文全文.md").read_text(encoding="utf-8")
    before_lines, after_lines = before.splitlines(), after.splitlines()

    def same(label, pattern):
        old = re.findall(pattern, before, re.M | re.S)
        new = re.findall(pattern, after, re.M | re.S)
        assert old == new, f"受保护内容变化：{label}"
        print(f"PASS：{label}保持不变（{len(old)} 项）。")

    assert before.split("---", 2)[:2] == after.split("---", 2)[:2], "YAML 变化"
    same("章节标题与编号", r"^#{1,4} [^\n]*")
    same("全部行内及独立公式", r"\$\$.*?\$\$|(?<!\$)\$(?!\$)[^$\n]*\$(?!\$)")
    same("表格行及数值", r"^\|[^\n]*")
    same("图注、路径、图表标签", r"^!\[[^\n]*|^:[^\n]*|\{#(?:eq|fig|tbl):[^}]+\}")
    same("交叉引用顺序", r"\[@(?:eq|fig|tbl):[^\]]+\]")
    same("文献引用与条目编号顺序", r"\[\d+(?:[-,]\d+)*\]")
    assert before.split("# 参考文献", 1)[1] == after.split("# 参考文献", 1)[1], "书目变化"
    # 唯一新增阿拉伯数字是第六章补充的“第 4 章”跨章引用。
    assert re.findall(r"\d+(?:\.\d+)?", before) == re.findall(
        r"\d+(?:\.\d+)?", after.replace("两站采用第 4 章提出的", "两站采用提出的")
    ), "实验数字或参数变化"
    print("PASS：全部数字与参数保持不变（豁免新增的第 4 章跨章引用）。")

    sections = section_lines(after_lines)
    changed = Counter()
    for tag, i, j, a, b in SequenceMatcher(None, before_lines, after_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        assert tag != "delete", "出现整行删除，请人工复核"
        for pos in range(a, b):
            if after_lines[pos].strip():
                assert sections[pos] in ALLOWED_SECTIONS, f"范围外修改：{sections[pos]}"
                changed[sections[pos]] += 1
    print(f"PASS：修改限于 {len(changed)} 个小节，共 {sum(changed.values())} 个正文段落。")
    print("段落清单：" + "；".join(f"{key}（{value}）" for key, value in changed.items()))

    for forbidden in ("BA-IMM-UKF", "传统 IMM 在粗量测下的协方差低估", "由先验标定与期望模态交互层、有界协方差自适应推断层串联"):
        assert forbidden not in after, f"遗留混淆表述：{forbidden}"
    assert "标准 IMM 假设目标在有限个运动模态之间按马尔可夫链随机切换" in after
    assert "不改变各 UKF 子滤波器的非线性预测与量测更新过程" in after
    for term in ("IMM", "UKF", "IMM-UKF", "BA-IMM"):
        # 按完整名称分别计数，排除复合算法名称中的子串。
        count = len(re.findall(r"(?<![A-Za-z-])" + re.escape(term) + r"(?![A-Za-z-])", after))
        print(f"术语独立出现次数：{term} = {count}")
    print("PASS：自动核查完成；算法层次与对比实现的人工核查见本轮修订记录。")


if __name__ == "__main__":
    main()
