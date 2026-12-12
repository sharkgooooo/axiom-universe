"""Assemble a one-document ChatGPT project from the public rules."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def rules():
    folder = ROOT / "axiom-universe"
    main = (folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
    main = re.sub(r"\[([^\]]+)\]\(references/[^)]+\)", r"《\1》", main)
    sections = [main] + [(folder / "references" / (name + ".md")).read_text(
        encoding="utf-8") for name in ("worlds", "review", "save")]
    return "\n\n".join(s.strip() for s in sections) + "\n"


def build(dest, text, kind="通用"):
    files = {
        "公理宇宙.md": text,
        "项目指令.txt": (ROOT / "项目指令.txt").read_text(encoding="utf-8"),
        "先读我.txt": f"""公理宇宙 v1.0.0 · {kind}项目版

解压后只需上传「公理宇宙.md」到单独的 ChatGPT 项目。
把「项目指令.txt」全文粘贴到项目指令，也可直接发在首条消息里。
同一项目只使用一个版本。主持规则含验模示例，想自己发现就先别翻。

发送「启动公理宇宙。随机宇宙，提示 0，隐藏现实映射。只给我开局卡。」
也能说「自由创世，等我写出规则再开始」或「指定宇宙，几何空间，本科难度」。
离开前发「完整存档」，保留返回的 JSON 和开局卡。新对话带回两者，
说「恢复并审查，告诉我停在哪里」。快照只用于定位。
游戏不依赖 Python 或付费接口。模型可能误判，请独立复查重要证明。
"""}
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as out:
        for filename, data in files.items():
            out.writestr(filename, data)
    with ZipFile(dest) as check:
        assert check.testzip() is None
        assert all(check.read(k).decode("utf-8") == v for k, v in files.items())


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "axiom-universe-project-v1.0.0.zip",
          rules())
