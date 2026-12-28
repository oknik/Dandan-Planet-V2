"""预生成所有语音到后端 audio/ 缓存，运行时命中缓存、不再依赖网络。

用法：
    python backend/precache_voices.py --dry-run     # 只统计要生成多少条
    python backend/precache_voices.py               # 全量生成（断点续传）
"""
import argparse
import asyncio
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

import edge_tts

from tts import ZH_CHILD, EN_CHILD  # 与后端 get_text 完全同源

BASE = Path(__file__).resolve().parent
MINIPROGRAM = BASE.parent / "miniprogram"
AUDIO = BASE / "audio"
ZH, EN = ZH_CHILD, EN_CHILD
PROXY = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
CONCURRENCY = 3


def hash_name(text, voice):
    return hashlib.sha256(("kids-v1:" + voice + ":" + text.strip()).encode()).hexdigest()


class Collector:
    def __init__(self):
        self.items = {}  # (text, voice) -> source

    def add(self, text, voice, source):
        if not isinstance(text, str):
            return
        text = text.strip()
        if not text:
            return
        self.items.setdefault((text, voice), source)

    def from_db(self):
        con = sqlite3.connect(BASE / "data" / "se_project.db")
        try:
            for (name,) in con.execute("select name from chinese_pinyin"):
                self.add(name, EN, "db:pinyin")
            for letter, word in con.execute("select letter, word from letters"):
                self.add(letter, EN, "db:letter")
                self.add(word, EN, "db:letter-word")
            for (word,) in con.execute("select word from words"):
                self.add(word, EN, "db:word")
            for (content,) in con.execute("select content from chinese_hanzi"):
                for ch in json.loads(content):
                    self.add(ch, ZH, "db:hanzi")
            for (name,) in con.execute("select name from picture_books"):
                self.add(name, ZH, "db:book-title")
        finally:
            con.close()

    def from_js_literals(self):
        # 从所有页面 JS 提取字符串字面量：中文文案用中文声音，en: 前缀的英文用英文声音
        pat = re.compile(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"")
        for js in list((MINIPROGRAM / "pages").rglob("*.js")) + list((MINIPROGRAM / "utils").glob("*.js")):
            if "node_modules" in js.parts:
                continue
            text = js.read_text(encoding="utf-8", errors="ignore")
            for m in pat.finditer(text):
                s = m.group(1) or m.group(2) or ""
                if "${" in s or len(s) >= 120:
                    continue
                if s.startswith("zh:"):
                    self.add(s[3:], ZH, "js:clip-zh")
                elif s.startswith("en:"):
                    self.add(s[3:], EN, "js:clip-en")
                elif re.search(r"[\u4e00-\u9fff]", s):
                    self.add(s, ZH, "js:literal")

    def from_fox_books(self):
        # 分级绘本的英文句子，走英文声音（最容易超时的长句）
        for f in (BASE / "data" / "private-fox").glob("*/lines.json"):
            for line in json.loads(f.read_text(encoding="utf-8")):
                self.add(line, EN, "fox:line")

    def from_world_books(self):
        # 双语世界绘本：英文句子 + 中文翻译
        r = subprocess.run(
            ["node", "-e", "console.log(JSON.stringify(require('./pages/read/world.js')))"],
            cwd=MINIPROGRAM, capture_output=True, text=True, encoding="utf-8",
        )
        if r.returncode != 0:
            print("  [warn] world.js 导出失败，跳过：", r.stderr.strip()[:200])
            return
        for book in json.loads(r.stdout):
            self.add(book.get("name"), EN, "world:title")
            self.add(book.get("zh"), ZH, "world:title-zh")
            for en, zh in book.get("lines", []):
                self.add(en, EN, "world:line")
                self.add(zh, ZH, "world:line-zh")

    def from_numbers(self):
        # 数学题里 sayHint 会单独读数字，统一中文声音
        for n in range(0, 21):
            self.add(str(n), ZH, "math:number")
        for s in "零一二三四五六七八九十":
            self.add(s, ZH, "math:cn-number")

    def from_math_dynamic(self):
        # 运行时拼接的数学文案：枚举数字范围内所有可能组合
        nums = range(1, 11)  # pace 最大 10 以内
        for n1 in nums:
            for n2 in nums:
                # basket：搬苹果
                for op, put_in, take_out in (("+", "再放进", "请拿出"), ("-", "再放进", "请拿出")):
                    verb = put_in if op == "+" else take_out
                    self.add(f"篮子里有{n1}个苹果，{verb}{n2}个。拖一拖，也可以点一下苹果。", ZH, "math:dynamic")
                add = "放进去"
                remove = "拿出来"
                self.add(f"原来有{n1}个，{add}{n2}个，现在有几个？", ZH, "math:dynamic")
                self.add(f"原来有{n1}个，{remove}{n2}个，现在有几个？", ZH, "math:dynamic")
                ans_add, ans_sub = n1 + n2, n1 - n2
                self.add(f"原来有{n1}个，{add}{n2}个，现在有{ans_add}个。", ZH, "math:dynamic")
                if ans_sub >= 0:
                    self.add(f"原来有{n1}个，{remove}{n2}个，现在有{ans_sub}个。", ZH, "math:dynamic")
                self.add(f"数对啦！{n1}加{n2}等于{ans_add}", ZH, "math:dynamic")
                if ans_sub >= 0:
                    self.add(f"数对啦！{n1}减{n2}等于{ans_sub}", ZH, "math:dynamic")
                for k in range(1, n2 + 1):
                    self.add(f"还要{add}{k}个。点上面的苹果吧。", ZH, "math:dynamic")
                    self.add(f"还要{remove}{k}个。点上面的苹果吧。", ZH, "math:dynamic")
                # practice：比大小 / 算一算
                self.add(f"左边有{n1}块，右边有{n2}块。大嘴巴朝着多的一边。", ZH, "math:dynamic")
                self.add(f"先放{n1}块西瓜，再加{n2}块，现在有几块？", ZH, "math:dynamic")
                self.add(f"先放{n1}块西瓜，拿走{n2}块，现在有几块？", ZH, "math:dynamic")
                self.add(f"先放{n1}块西瓜，再加{n2}块，现在是{ans_add}块，点亮起来的数字吧。", ZH, "math:dynamic")
                if ans_sub >= 0:
                    self.add(f"先放{n1}块西瓜，拿走{n2}块，现在是{ans_sub}块，点亮起来的数字吧。", ZH, "math:dynamic")
        # count：看图数数
        for total in range(1, 6):
            self.add(f"{total}。都点到了！一共有几个？可以说出来，也可以选数字。", ZH, "math:dynamic")
        for n in range(1, 11):
            seq = "，".join(str(i) for i in range(1, n + 1))
            self.add(f"跟我数，{seq}。选最后一个数。", ZH, "math:dynamic")

    def collect(self):
        self.from_db()
        self.from_fox_books()
        self.from_world_books()
        self.from_js_literals()
        self.from_numbers()
        self.from_math_dynamic()
        return self.items


def ready(path):
    return path.is_file() and path.stat().st_size > 512


async def synthesize(text, voice, out):
    speech = edge_tts.Communicate(
        text, voice, rate="-5%", pitch="+12Hz", proxy=PROXY,
        connect_timeout=10, max_retries=2,
    )
    await speech.save(out)


async def generate_one(sem, text, voice, source):
    name = hash_name(text, voice)
    target = AUDIO / (name + ".mp3")
    if ready(target):
        return "cached", source, text
    tmp = AUDIO / (name + ".part")
    for attempt in range(3):
        try:
            async with sem:
                await asyncio.wait_for(synthesize(text, voice, str(tmp)), 45)
            if ready(tmp):
                tmp.replace(target)
                return "ok", source, text
            err = "empty output"
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
        finally:
            tmp.unlink(missing_ok=True)
    return "FAIL " + err, source, text


async def main_async(items, limit=0):
    AUDIO.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(CONCURRENCY)
    tasks = [generate_one(sem, t, v, s) for (t, v), s in items.items()]
    if limit:
        for coro in tasks[limit:]:
            coro.close()
        tasks = tasks[:limit]
    stats = Counter()
    failures = []
    done = 0
    for coro in asyncio.as_completed(tasks):
        status, source, text = await coro
        key = status.split()[0]
        stats[key] += 1
        if key == "FAIL":
            failures.append((source, text, status))
        done += 1
        if done % 25 == 0 or done == len(tasks):
            print(f"  进度 {done}/{len(tasks)}  成功={stats['ok']} 缓存={stats['cached']} 失败={stats['FAIL']}", flush=True)
    return stats, failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="只生成前 N 条（调试用）")
    args = ap.parse_args()

    print("收集文本中...")
    items = Collector().collect()
    sources = Counter(items.values())
    print(f"共 {len(items)} 条唯一语音（按来源）：")
    for src, n in sources.most_common():
        print(f"  {src}: {n}")
    cached = sum(1 for (t, v) in items if ready(AUDIO / (hash_name(t, v) + ".mp3")))
    print(f"其中已缓存 {cached} 条，需生成 {len(items) - cached} 条")

    if args.dry_run:
        return

    stats, failures = asyncio.run(main_async(items, args.limit))
    print("\n最终统计：", dict(stats))
    if failures:
        print(f"\n失败 {len(failures)} 条（下次重跑可断点续传）：")
        for src, text, status in failures[:30]:
            print(f"  [{src}] {text[:60]} -> {status}")


if __name__ == "__main__":
    main()
