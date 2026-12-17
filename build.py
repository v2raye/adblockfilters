#!/usr/bin/env python3
"""精简版 AdBlock 规则合并构建脚本（零第三方依赖）。

工作流程：
1. 从上游 217heidai/adblockfilters (dist 分支，失败回退 Releases) 拉取最新成品：
   - adblockdns.txt / adblockdnslite.txt
   - adblockfilters.txt / adblockfilterslite.txt
2. 读取本地 custom/block.txt、custom/sources.txt（外部规则 URL）、custom/white.txt。
3. 合并去重（父域名覆盖子域名，自定义白名单与放行规则优先生效），
   自定义规则同时生效于完整版与 Lite 版。
4. 仅输出 5 个目标客户端规则（完整版 + Lite 版）：
   - AdGuardHome / AdGuard DNS : adblockdns.txt / adblockdnslite.txt
   - AdGuard 浏览器规则         : adblockfilters.txt / adblockfilterslite.txt
   - Surge                     : adblocksurge.list / adblocksurgelite.list
   - Mihomo (Clash Meta)       : adblockmihomo.yaml / adblockmihomolite.yaml
   - MosDNS                    : adblockmosdns.txt / adblockmosdnslite.txt
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

UPSTREAM_REPO = os.environ.get("UPSTREAM_REPO", "217heidai/adblockfilters")
TARGET_REPO = os.environ.get("GITHUB_REPOSITORY", "v2raye/adblockfilters")

UPSTREAM_FILES = (
    "adblockdns.txt",
    "adblockdnslite.txt",
    "adblockfilters.txt",
    "adblockfilterslite.txt",
)

COSMETIC_PREFIXES = ("##", "#@#", "#?#", "#$#", "#%#")
COSMETIC_MARKERS = ("##", "#@#", "#?#", "#$#", "#%#")

RE_IPV4 = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?$")
RE_DOMAIN = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9][a-z0-9-]{0,61}[a-z0-9]$"
)
LOCAL_HOST_IGNORE = {
    "localhost",
    "localhost.localdomain",
    "local",
    "broadcasthost",
    "ip6-localhost",
    "ip6-loopback",
    "0.0.0.0",
}


def now_cst() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def is_valid_host_or_ip(value: str) -> bool:
    if not value or len(value) > 253:
        return False
    if RE_IPV4.match(value):
        ip_part = value.split(":", 1)[0]
        return all(0 <= int(x) <= 255 for x in ip_part.split("."))
    return bool(RE_DOMAIN.match(value))


def normalize_domain(raw: str) -> str | None:
    d = raw.strip().lower().strip(".")
    if d.startswith("*."):
        d = d[2:]
    if d.startswith("+."):
        d = d[2:]
    if is_valid_host_or_ip(d):
        return d
    return None


def fetch_url(url: str, timeout: int = 30, retries: int = 3) -> str:
    last_err: Exception | None = None
    headers = {"User-Agent": "adblockfilters-lite-builder/1.0"}
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ctype = (resp.headers.get("Content-Type") or "").lower()
                if "text/html" in ctype:
                    raise ValueError(f"unexpected Content-Type: {ctype}")
                data = resp.read()
                return data.decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(attempt * 2)
    raise RuntimeError(f"failed to fetch {url}: {last_err}")


def fetch_upstream_file(filename: str, upstream_dir: Path | None) -> str:
    if upstream_dir is not None:
        local_path = upstream_dir / filename
        if not local_path.exists():
            raise FileNotFoundError(f"missing offline upstream file: {local_path}")
        return local_path.read_text(encoding="utf-8", errors="replace")

    urls = [
        f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/dist/{filename}",
        f"https://github.com/{UPSTREAM_REPO}/releases/download/rule/{filename}",
    ]
    errors: list[str] = []
    for url in urls:
        try:
            text = fetch_url(url)
            if len(text.splitlines()) < 10:
                raise ValueError("file unexpectedly short")
            print(f"[upstream] fetched {filename} from {url}")
            return text
        except Exception as exc:
            errors.append(f"{url} -> {exc}")
    raise RuntimeError(f"cannot fetch upstream {filename}: {'; '.join(errors)}")


def parse_upstream_dns(text: str) -> tuple[set[str], set[str]]:
    block: set[str] = set()
    unblock: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("!", "#", "[")):
            continue
        if line.startswith("||") and line.endswith("^"):
            dom = normalize_domain(line[2:-1])
            if dom:
                block.add(dom)
        elif line.startswith("@@||") and line.endswith("^"):
            dom = normalize_domain(line[4:-1])
            if dom:
                unblock.add(dom)
    return block, unblock


def parse_upstream_filters(text: str) -> tuple[set[str], set[str]]:
    var_rules: set[str] = set()
    filters: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("!", "[")):
            continue
        if line.startswith("#%#var"):
            var_rules.add(line)
        elif line.startswith("#") and not line.startswith(COSMETIC_PREFIXES):
            continue
        else:
            filters.add(line)
    return var_rules, filters


def parse_custom_rules(
    lines: Iterable[str],
) -> tuple[set[str], set[str], set[str], set[str]]:
    """解析混合格式的自定义规则，返回 (block_domains, unblock_domains, var_rules, filter_rules)。"""
    block: set[str] = set()
    unblock: set[str] = set()
    var_rules: set[str] = set()
    filters: set[str] = set()

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        # 浏览器元素隐藏 / 脚本注入规则（需优先于 # 注释判断）
        if line.startswith("#%#var"):
            var_rules.add(line)
            continue
        if line.startswith(COSMETIC_PREFIXES):
            filters.add(line)
            continue

        # 注释与常见 YAML 列表头
        if line.startswith(("!", "#", "[")) or line.lower() == "payload:":
            continue

        # 包含网页过滤分隔符（如 example.com##.ad）
        if any(marker in line for marker in COSMETIC_MARKERS):
            filters.add(line)
            continue

        # 去除行尾 # 注释（非网页过滤规则场景）
        if " #" in line:
            line = line.split(" #", 1)[0].strip()
            if not line:
                continue

        # AdGuard 放行规则：@@||domain^ 或 @@||domain^|
        if line.startswith("@@||"):
            if line.endswith("^") or line.endswith("^|"):
                body = line[4:-2] if line.endswith("^|") else line[4:-1]
                if "/" not in body and "$" not in body and "*" not in body.lstrip("*."):
                    dom = normalize_domain(body)
                    if dom:
                        unblock.add(dom)
                        continue
            filters.add(line)
            continue

        # AdGuard 拦截规则：||domain^
        if line.startswith("||"):
            if line.endswith("^"):
                body = line[2:-1]
                if "/" not in body and "$" not in body and "*" not in body.lstrip("*."):
                    dom = normalize_domain(body)
                    if dom:
                        block.add(dom)
                        continue
            filters.add(line)
            continue

        # 正则规则：/REGEX/
        if line.startswith("/") and line.endswith("/") and len(line) > 2:
            filters.add(line)
            continue

        # Hosts 格式：0.0.0.0 example.com / 127.0.0.1 example.com
        if line.startswith(("0.0.0.0 ", "0.0.0.0\t", "127.0.0.1 ", "127.0.0.1\t")):
            parts = line.split("#", 1)[0].split()
            if len(parts) >= 2 and parts[1].lower() not in LOCAL_HOST_IGNORE:
                dom = normalize_domain(parts[1])
                if dom:
                    block.add(dom)
            continue

        # MosDNS / V2Ray 格式：domain:example.com / full:example.com
        if line.startswith(("domain:", "full:")):
            dom = normalize_domain(line.split(":", 1)[1])
            if dom:
                block.add(dom)
            continue

        # Surge / Clash 列表格式：DOMAIN-SUFFIX,example.com / DOMAIN,example.com
        upper = line.upper()
        if upper.startswith(("DOMAIN-SUFFIX,", "DOMAIN,", "HOST-SUFFIX,", "HOST,")):
            parts = line.split(",")
            if len(parts) >= 2:
                dom = normalize_domain(parts[1])
                if dom:
                    block.add(dom)
            continue

        # Mihomo YAML 条目：- '+.example.com' / - ".example.com" / '+.example.com'
        if line.startswith("- "):
            candidate = line[2:].strip().strip("'\"")
            dom = normalize_domain(candidate)
            if dom:
                block.add(dom)
                continue
        if line.startswith(("'+.", '"+.', "+.", ".")):
            candidate = line.strip("'\"")
            dom = normalize_domain(candidate)
            if dom:
                block.add(dom)
                continue

        # 纯域名（或 IP）
        dom = normalize_domain(line)
        if dom:
            block.add(dom)
            continue

        # 其余复杂 AdGuard 过滤语法统一保留到 adblockfilters
        filters.add(line)

    return block, unblock, var_rules, filters


def load_whitelist(path: Path) -> tuple[set[str], set[str]]:
    """返回 (白名单域名集合, 白名单原始规则行集合)。"""
    white_domains: set[str] = set()
    white_raw: set[str] = set()
    if not path.exists():
        return white_domains, white_raw

    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") and not line.startswith(COSMETIC_PREFIXES):
            continue
        if line.startswith("!"):
            continue
        white_raw.add(line)
        candidate = line
        if candidate.startswith("||") and candidate.endswith("^"):
            candidate = candidate[2:-1]
        dom = normalize_domain(candidate)
        if dom:
            white_domains.add(dom)
    return white_domains, white_raw


def load_custom_sources(path: Path) -> list[str]:
    if not path.exists():
        return []
    urls: list[str] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "!")):
            continue
        if line.startswith(("http://", "https://")):
            urls.append(line)
    return urls


def dedup_domains(domains: set[str]) -> list[str]:
    """去重并排序：若父域名已在集合中，则移除其所有子域名（IPv4 保持原样）。"""
    result: list[str] = []
    for d in sorted(domains):
        if RE_IPV4.match(d):
            result.append(d)
            continue
        parts = d.split(".")
        if len(parts) > 2 and any(
            ".".join(parts[i:]) in domains for i in range(1, len(parts) - 1)
        ):
            continue
        result.append(d)
    return result


def write_adguardhome(
    out_path: Path,
    block_list: list[str],
    unblock_list: list[str],
    meta: dict[str, str],
    is_lite: bool,
) -> None:
    title = "AdBlock DNS Lite" if is_lite else "AdBlock DNS"
    suffix = "Lite 版仅针对国内域名拦截（含全部自定义规则）。" if is_lite else ""
    lines = [
        "!",
        f"! Title: {title}",
        f"! Description: 适用于 AdGuard、AdGuardHome 的去广告合并规则，基于 {UPSTREAM_REPO} 并合并自定义规则。{suffix}",
        f"! Homepage: {meta['homepage']}",
        f"! Source: {meta['raw_base']}/{out_path.name}",
        f"! Version: {meta['version']}",
        f"! Last modified: {meta['time']}",
        f"! Blocked domains: {len(block_list)}",
        f"! unBlocked domains: {len(unblock_list)}",
        "!",
    ]
    lines.extend(f"||{d}^" for d in block_list)
    lines.extend(f"@@||{d}^" for d in unblock_list)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_adguard(
    out_path: Path,
    var_list: list[str],
    filter_list: list[str],
    meta: dict[str, str],
    is_lite: bool,
) -> None:
    title = "AdBlock Filter Lite" if is_lite else "AdBlock Filter"
    suffix = "Lite 版仅针对国内域名拦截（含全部自定义规则）。" if is_lite else ""
    lines = [
        "!",
        f"! Title: {title}",
        f"! Description: 适用于 AdGuard 浏览器插件的去广告补充规则，基于 {UPSTREAM_REPO} 并合并自定义规则。{suffix}",
        f"! Homepage: {meta['homepage']}",
        f"! Source: {meta['raw_base']}/{out_path.name}",
        f"! Version: {meta['version']}",
        f"! Last modified: {meta['time']}",
        f"! Blocked Filters: {len(filter_list)}",
        "!",
    ]
    lines.extend(var_list)
    lines.extend(filter_list)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_surge(
    out_path: Path,
    block_list: list[str],
    meta: dict[str, str],
    is_lite: bool,
) -> None:
    title = "AdBlock Surge Lite" if is_lite else "AdBlock Surge"
    suffix = "Lite 版仅针对国内域名拦截（含全部自定义规则）。" if is_lite else ""
    raw_url = f"{meta['raw_base']}/{out_path.name}"
    lines = [
        "#",
        f"#!name={title}",
        f"#!desc=适用于 Surge 的去广告合并规则，基于 {UPSTREAM_REPO} 并合并自定义规则。{suffix}",
        f"#!homepage={meta['homepage']}",
        f"#!raw-url={raw_url}",
        "#!tag=AdBlock",
        "# Example snippet:",
        "# [Rule]",
        f"# DOMAIN-SET,{raw_url},REJECT",
        "#!system=iOS, iPadOS, macOS",
        f"#!date={meta['time']}",
        f"#!support={len(block_list)}",
        "#!proxy-select=REJECT",
        "#",
    ]
    lines.extend(f".{d}" for d in block_list)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_mihomo(
    out_path: Path,
    block_list: list[str],
    meta: dict[str, str],
    is_lite: bool,
) -> None:
    title = "AdBlock Clash Meta(Mihomo) Lite" if is_lite else "AdBlock Clash Meta(Mihomo)"
    suffix = "Lite 版仅针对国内域名拦截（含全部自定义规则）。" if is_lite else ""
    lines = [
        "payload:",
        "  #",
        f"  # Title: {title}",
        f"  # Description: 适用于 Clash Meta(Mihomo) 的去广告合并规则，基于 {UPSTREAM_REPO} 并合并自定义规则。{suffix}",
        f"  # Homepage: {meta['homepage']}",
        f"  # Source: {meta['raw_base']}/{out_path.name}",
        f"  # Version: {meta['version']}",
        f"  # Last modified: {meta['time']}",
        f"  # Blocked domains: {len(block_list)}",
        "  #",
    ]
    lines.extend(f"  - '+.{d}'" for d in block_list)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_mosdns(
    out_path: Path,
    block_list: list[str],
    meta: dict[str, str],
    is_lite: bool,
) -> None:
    title = "AdBlock MosDNS Lite" if is_lite else "AdBlock MosDNS"
    suffix = "Lite 版仅针对国内域名拦截（含全部自定义规则）。" if is_lite else ""
    lines = [
        "#",
        f"# Title: {title}",
        f"# Description: 适用于 MosDNS 的去广告合并规则，基于 {UPSTREAM_REPO} 并合并自定义规则。{suffix}",
        f"# Homepage: {meta['homepage']}",
        f"# Source: {meta['raw_base']}/{out_path.name}",
        f"# Version: {meta['version']}",
        f"# Last modified: {meta['time']}",
        f"# Blocked domains: {len(block_list)}",
        "#",
    ]
    lines.extend(block_list)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_variant(
    out_dir: Path,
    up_block: set[str],
    up_unblock: set[str],
    up_var: set[str],
    up_filters: set[str],
    custom_block: set[str],
    custom_unblock: set[str],
    custom_var: set[str],
    custom_filters: set[str],
    white_domains: set[str],
    white_raw: set[str],
    meta: dict[str, str],
    is_lite: bool,
) -> dict[str, int]:
    # 优先级：自定义白名单 & 自定义放行 > 自定义拦截 > 上游规则
    merged_block = (up_block | custom_block) - white_domains - custom_unblock
    merged_unblock = (up_unblock - custom_block) | custom_unblock

    block_list = dedup_domains(merged_block)
    unblock_list = dedup_domains(merged_unblock)

    var_list = sorted((up_var | custom_var) - white_raw)
    filter_list = sorted((up_filters | custom_filters) - white_raw)

    suffix = "lite" if is_lite else ""
    write_adguardhome(out_dir / f"adblockdns{suffix}.txt", block_list, unblock_list, meta, is_lite)
    write_adguard(out_dir / f"adblockfilters{suffix}.txt", var_list, filter_list, meta, is_lite)
    write_surge(out_dir / f"adblocksurge{suffix}.list", block_list, meta, is_lite)
    write_mihomo(out_dir / f"adblockmihomo{suffix}.yaml", block_list, meta, is_lite)
    write_mosdns(out_dir / f"adblockmosdns{suffix}.txt", block_list, meta, is_lite)

    return {
        "block": len(block_list),
        "unblock": len(unblock_list),
        "filters": len(filter_list) + len(var_list),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build slim adblock filters for 5 clients.")
    parser.add_argument("--custom-dir", type=Path, default=Path("custom"))
    parser.add_argument("--out-dir", type=Path, default=Path(".cache/out"))
    parser.add_argument(
        "--upstream-dir",
        type=Path,
        default=None,
        help="Optional local directory with upstream files (for offline testing).",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # 1. 并发拉取上游 4 个基础文件
    upstream_contents: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        future_map = {
            pool.submit(fetch_upstream_file, fname, args.upstream_dir): fname
            for fname in UPSTREAM_FILES
        }
        for fut in as_completed(future_map):
            fname = future_map[fut]
            upstream_contents[fname] = fut.result()

    # 2. 读取本地自定义规则与白名单
    custom_block: set[str] = set()
    custom_unblock: set[str] = set()
    custom_var: set[str] = set()
    custom_filters: set[str] = set()

    local_block_file = args.custom_dir / "block.txt"
    if local_block_file.exists():
        b, u, v, flt = parse_custom_rules(
            local_block_file.read_text(encoding="utf-8", errors="replace").splitlines()
        )
        custom_block |= b
        custom_unblock |= u
        custom_var |= v
        custom_filters |= flt
        print(
            f"[custom] block.txt: block={len(b)}, unblock={len(u)}, filters={len(flt) + len(v)}"
        )

    # 3. 拉取自定义外部规则源（custom/sources.txt）
    source_urls = load_custom_sources(args.custom_dir / "sources.txt")
    failed_sources: list[str] = []
    if source_urls:
        with ThreadPoolExecutor(max_workers=min(4, len(source_urls))) as pool:
            fmap = {pool.submit(fetch_url, url): url for url in source_urls}
            for fut in as_completed(fmap):
                url = fmap[fut]
                try:
                    text = fut.result()
                    b, u, v, flt = parse_custom_rules(text.splitlines())
                    custom_block |= b
                    custom_unblock |= u
                    custom_var |= v
                    custom_filters |= flt
                    print(
                        f"[custom-url] {url}: block={len(b)}, unblock={len(u)}, filters={len(flt) + len(v)}"
                    )
                except Exception as exc:
                    print(f"[custom-url][ERROR] {url}: {exc}", file=sys.stderr)
                    failed_sources.append(url)

    if failed_sources:
        failed_file = args.out_dir.parent / "failed_sources.txt"
        failed_file.write_text("\n".join(failed_sources) + "\n", encoding="utf-8")

    white_domains, white_raw = load_whitelist(args.custom_dir / "white.txt")
    print(f"[custom] white.txt: domains={len(white_domains)}, raw={len(white_raw)}")

    # 4. 生成完整版 & Lite 版（共 5 个客户端）
    ts = now_cst()
    sha = os.environ.get("GITHUB_SHA", "")[:7]
    version = ts.strftime("%Y%m%d%H%M%S") + (f"-{sha}" if sha else "")
    meta = {
        "homepage": f"https://github.com/{TARGET_REPO}",
        "raw_base": f"https://raw.githubusercontent.com/{TARGET_REPO}/dist",
        "version": version,
        "time": ts.strftime("%Y/%m/%d %H:%M:%S"),
    }

    up_full_b, up_full_u = parse_upstream_dns(upstream_contents["adblockdns.txt"])
    up_full_v, up_full_f = parse_upstream_filters(upstream_contents["adblockfilters.txt"])
    stats_full = build_variant(
        args.out_dir,
        up_full_b,
        up_full_u,
        up_full_v,
        up_full_f,
        custom_block,
        custom_unblock,
        custom_var,
        custom_filters,
        white_domains,
        white_raw,
        meta,
        is_lite=False,
    )

    up_lite_b, up_lite_u = parse_upstream_dns(upstream_contents["adblockdnslite.txt"])
    up_lite_v, up_lite_f = parse_upstream_filters(upstream_contents["adblockfilterslite.txt"])
    stats_lite = build_variant(
        args.out_dir,
        up_lite_b,
        up_lite_u,
        up_lite_v,
        up_lite_f,
        custom_block,
        custom_unblock,
        custom_var,
        custom_filters,
        white_domains,
        white_raw,
        meta,
        is_lite=True,
    )

    print(
        f"[done] Full: block={stats_full['block']}, unblock={stats_full['unblock']}, filters={stats_full['filters']}"
    )
    print(
        f"[done] Lite: block={stats_lite['block']}, unblock={stats_lite['unblock']}, filters={stats_lite['filters']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
