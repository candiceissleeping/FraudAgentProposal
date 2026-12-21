"""Second pass helper: find the printed page number of each figure/table caption in the built PDF."""
import json, re, subprocess, sys
pdf = sys.argv[1]
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
texts = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), pdf, "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]
first = next(i for i, t in enumerate(texts) if re.search(r"第一章\s*緒論", t) and "目次" not in t and "...." not in t)
pages = {}
for i, t in enumerate(texts[first:], 1):
    for m in re.finditer(r"^([圖表] \d+\.\d+)：", t, re.M):
        pages.setdefault(m.group(1), i)
json.dump(pages, open("/tmp/cap_pages.json", "w"), ensure_ascii=False)
print(pages)
