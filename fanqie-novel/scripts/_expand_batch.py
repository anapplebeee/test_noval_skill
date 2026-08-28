import json
import os
import subprocess
import sys
import time
from pathlib import Path

PLAN = os.environ.get("FANQIE_EXPAND_PLAN", "scripts/plan-expand.json")
if not Path(PLAN).exists():
    print(f"计划文件不存在: {PLAN}（由分类榜探测脚本生成）")
    sys.exit(2)
ids = json.load(open(PLAN, encoding="utf-8"))
BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 0
SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 28
items = list(ids.items())
seg = items[BATCH * SIZE:(BATCH + 1) * SIZE]
fail = []
for k, (bid, name) in enumerate(seg):
    ok = False
    for attempt in (1, 2):  # 书级重试：间歇性拦截下第二次通常能过
        try:
            r = subprocess.run(
                [sys.executable, "scripts/crawl_fanqie.py", "--book", bid,
                 "--limit", "30", "--md", "--delay", "250,700"],
                capture_output=True, text=True, timeout=420)
            ok = "完成" in r.stdout and "失败 0" in r.stdout
            if "已完整" in r.stdout:
                ok = True
        except Exception as e:
            print(f"[{k+1}/{len(seg)}] TIMEOUT {name}: {e}", flush=True)
            continue
        if ok:
            break
        time.sleep(20)  # 失败冷却再试
    tag = "OK  " if ok else "FAIL"
    print(f"[{k+1}/{len(seg)}] {tag} {name}", flush=True)
    if not ok:
        fail.append(name)
print(f"== 批 {BATCH} 完成: {len(seg) - len(fail)}/{len(seg)}; 失败: {fail}")
