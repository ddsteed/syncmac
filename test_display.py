#!/usr/bin/env python3
"""测试终端 ANSI 转义码支持"""

import time

print("测试 1: 基本 ANSI 转义码")
print("第 1 行")
print("第 2 行")
print("第 3 行")
time.sleep(1)

print("\n清除 2 行...")
for _ in range(2):
    print("\033[1A\033[2K", end="", flush=True)
print("✓ 如果看到 '第 1 行' 保留，第 2、3 行消失，说明 ANSI 转义码工作正常")
time.sleep(2)

print("\n\n测试 2: 模拟进度显示")
print("→ 同步: doc")
print("  源: /Users/fengh/Documents")
print("  目标: /Volumes/BACKUP/MAC/fengh")
print()

count = 0
for spinner, files in [("⠏", 88203), ("⠴", 106483), ("⠇", 153376)]:
    if count == 0:
        print(f"{spinner} 正在扫描目录... ({files} 个文件)")
    else:
        # 清除上一行
        print("\033[1A\033[2K", end="", flush=True)
        # 显示新内容
        print(f"{spinner} 正在扫描目录... ({files} 个文件)")
    count += 1
    time.sleep(0.8)

print("\n✓ 如果只显示最后一行（153376），说明更新逻辑工作正常")
print("✓ 如果显示多行，说明终端不支持 ANSI 转义码或输出被重定向")
