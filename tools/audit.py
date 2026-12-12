"""AU/1 full-save structural preflight. No mathematical certification."""
import json
import re
import sys
from graphlib import TopologicalSorter, CycleError
from pathlib import Path


class Invalid(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def unique(items):
    out = {}
    for k, v in items:
        require(k not in out, f"重复键 {k}")
        out[k] = v
    return out


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique)


def words(value):
    return isinstance(value, str) and bool(value.strip())


def record(obj, fields):
    require(isinstance(obj, dict) and set(fields.split()) <= obj.keys(),
            "缺字段或对象格式错误，应有 " + fields)


def order(graph):
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as err:
        raise Invalid("循环依赖 " + str(err.args[1])) from err


def indexed(items, pattern):
    require(isinstance(items, list), "应为数组")
    out = {}
    for item in items:
        record(item, "id")
        key = item["id"]
        require(words(key) and re.fullmatch(pattern, key), "编号错误")
        require(key not in out, f"重复编号 {key}")
        out[key] = item
    return out


def audit(doc, baseline=None):
    record(doc, "format kind active hint mapping worlds")
    require(doc["format"] == "AU/1", "未知格式")
    require(doc["kind"] == "full", "仅支持完整档，快照不可直接授信")
    require(type(doc["hint"]) is int and 0 <= doc["hint"] <= 4
            and type(doc["mapping"]) is bool, "提示或映射值非法")
    worlds = indexed(doc["worlds"], r"W[1-9]\d*")
    require(words(doc["active"]) and doc["active"] in worlds, "活动世界不存在")
    parents, result = {}, {}
    for wid, world in worlds.items():
        record(world, "name parent change lock model entries history")
        par = world["parent"]
        require(par is None or (words(par) and par in worlds), "父世界缺失")
        parents[wid] = [] if par is None else [par]
        require(all(words(world[k]) for k in ("name", "change", "model")),
                "世界信息为空")
        h = world["history"]
        require(isinstance(h, list) and h and all(map(words, h)), "缺历史")
        lock = world["lock"]
        record(lock, "logic scope language axioms")
        require(all(words(lock[k]) for k in ("language", "logic", "scope")),
                "锁缺原文")
        ax = lock["axioms"]
        require(isinstance(ax, dict) and all(re.fullmatch(r"A[1-9]\d*", k)
                and words(v) for k, v in ax.items()), "公理表错误")
        result[wid] = entries(world["entries"], ax)
    order(parents)
    if baseline is not None:
        audit(baseline)
        for old in baseline["worlds"]:
            key = old["id"]
            require(key in worlds and all(worlds[key][k] == old[k]
                    for k in ("parent", "lock", "change")), f"{key} 原锁或谱系变化")
    return result


def entries(items, ax):
    table = indexed(items, r"[DTCXMQ][1-9]\d*")
    graph = {key: [] for key in ax}
    allowed = dict(D=["有效"], T=["已证"], C=["开放", "已证", "已否定"],
                   X=["已核"], M=["已核"], Q=["开放", "已解决"])
    for key, row in table.items():
        record(row, "text status deps evidence by")
        k, state, deps = key[0], row["status"], row["deps"]
        require(words(row["text"]) and words(row["by"])
                and isinstance(row["evidence"], str), key + " 正文或依据错误")
        require(state in allowed[k] + ["待核验"], key + " 状态错误")
        require(isinstance(deps, list) and all(map(words, deps))
                and len(deps) == len(set(deps)), key + " 依赖格式错误")
        if k in "DTXM" and state != "待核验":
            require(words(row["evidence"]), key + " 缺证据")
        for dep in deps:
            require(dep in ax or dep in table, key + " 缺依赖 " + dep)
            if state != "待核验" and dep in table:
                valid = "DTM" if k == "X" else "DT"
                require(dep[0] in valid and table[dep].get("status") in allowed[dep[0]],
                        key + " 引用不可用 " + dep)
        graph[key] = deps.copy()
        if k in "CQ" and state in ("已证", "已否定", "已解决"):
            link = row.get("result")
            kinds = {"已证": "T", "已否定": "X", "已解决": "TX"}[state]
            require(words(link) and link in table and link[0] in kinds
                    and table[link].get("status") in allowed[link[0]], key + " 结案错误")
        else:
            require("result" not in row, key + " 意外结案引用")
    return order(graph)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("用法 python3 tools/audit.py 完整档.json [可信旧档.json]")
    try:
        prior = read(sys.argv[2]) if len(sys.argv) == 3 else None
        print("建议复核顺序", audit(read(sys.argv[1]), prior))
        print("仅结构通过，须逐条重验证据。", "已对照旧锁。" if prior else "未对照原锁。")
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        sys.exit(f"暂停导入，需复核：{exc}")
