"""Community package registry. Only data is read from a contributor's tree."""
import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parent
ACTIONS = {"images.inspect": "images.metadata.selected", "text.check": "text.input",
           "text.count": "text.input", "price.quote": "numbers.input"}
FIELDS = set("id name version author category description api action permission limit".split())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "重复 JSON 字段")
    return dict(pairs)


def read(path, limit=8192):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= limit, "文件无效或过大")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def version(p):
    return tuple(map(int, p["version"].split(".")))


def validate(p):
    require(isinstance(p, dict) and set(p) == FIELDS, "字段不全或包含额外字段")
    for name in FIELDS - {"limit", "api"}:
        v = p[name]
        require(isinstance(v, str) and v.strip() and not any(unicodedata.category(c) in ("Cc","Cf") for c in v),
                "文本不能为空或包含控制字符")
        require(len(v.encode("utf-16-le"))//2 <= dict(author=48, name=32, category=12, description=240).get(name,64),
                "字段过长")
    require(re.fullmatch(r"[a-z][a-z0-9-]{1,30}\.[a-z][a-z0-9-]{1,30}", p["id"])
            and not p["id"].startswith("daxing."), "插件 ID 不合法或使用官方前缀")
    require(re.fullmatch(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}",p["version"]), "版本必须是 x.y.z")
    require(type(p["api"]) is int and p["api"] == 1, "API 版本不兼容")
    require(ACTIONS.get(p["action"]) == p["permission"], "未批准的动作或权限")
    require(type(p["limit"]) is int and (1 <= p["limit"] <= 500 if p["action"]=="text.check"
            else p["limit"] == 0), "参数错误")


def catalog(root):
    folder = root / "community"
    require(not root.is_symlink() and not folder.is_symlink(), "不接受目录链接")
    packages = {}
    for path in sorted(folder.iterdir()):
        p = read(path)
        validate(p)
        require(path.name == p["id"]+".json", "文件名与 ID 不匹配")
        packages[p["id"]] = p
    require(len(packages) <= 500, "插件过多")
    return packages


def check(root, base=None, author=None):
    items = catalog(root)
    if base:
        old = catalog(base)
        require(old.keys() <= items.keys(), "下架需维护者单独处理")
        for key, p in items.items():
            before = old.get(key)
            if before == p:
                continue
            if author:
                require(key.split(".")[0] == author.lower(), "只有该发布者可以新增或升级此插件")
            if before:
                require(version(p)>version(before) and p["author"]==before["author"], "更新须升版本，作者变更须单独审核")
            print(key, p["version"], "权限", before["permission"] if before else "无", "→", p["permission"])
    print(len(items),"个社区插件通过校验")
    return list(items.values())


def release(root, out, key, revision, origin=None):
    items = check(root)
    revoked = read(root / "revoked.json", 65536)
    require(isinstance(revoked,list) and all(re.fullmatch("[A-F0-9]{64}",x) for x in revoked), "撤回摘要格式错误")
    require(0 < revision < 2**63, "无效序号")
    expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)
    feed = dict(revision=revision,expires=expires.isoformat(),packages=items,revoked=revoked)
    if origin is not None:
        require(re.fullmatch(r"[a-zA-Z0-9_-]{1,40}/[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}@[a-f0-9]{40}", origin),
                "来源应为 GitHub 上的 owner/repo@commit")
        feed["origin"] = origin
    payload = encode(feed)
    b64 = lambda x: base64.b64encode(x).decode("ascii")
    if not key:
        raise ValueError("必须指定目录签名密钥")
    signature = subprocess.run(["openssl","dgst","-sha256","-sign",str(key)],input=payload,
                               check=True,stdout=subprocess.PIPE).stdout
    with tempfile.TemporaryDirectory() as d:
        sig = Path(d)/"signature"
        sig.write_bytes(signature)
        subprocess.run(["openssl","dgst","-sha256","-verify",str(ROOT/"trust.pub"),
                        "-signature",str(sig)], input=payload, check=True)
    encoded = encode(dict(payload=b64(payload), signature=b64(signature)))
    require(len(encoded) <= 1024*1024, "目录超过 1 MB")
    out.mkdir(parents=True,exist_ok=True)
    for p in items:
        f = out / (p["id"]+"-"+p["version"]+".json")
        require(not f.exists() or f.read_bytes()==encode(p), "不能覆盖同名版本")
        f.write_bytes(encode(p))
    staged = out/"catalog.tmp"
    staged.write_bytes(encoded)
    os.replace(staged,out/"catalog.json")
    print("目录序号",revision,"SHA-256",hashlib.sha256(encoded).hexdigest())


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("cmd",choices=["check","new","preview","release"])
    cli.add_argument("--root",type=Path,default=ROOT)
    cli.add_argument("--base",type=Path)
    cli.add_argument("--author")
    cli.add_argument("--id")
    cli.add_argument("--out",type=Path,default=ROOT/"dist")
    cli.add_argument("--origin")
    cli.add_argument("--key",type=Path)
    cli.add_argument("--revision",type=int,default=0)
    args=cli.parse_args()
    if args.cmd=="new":
        p=dict(id=args.id, name="我的标题检查", version="1.0.0", author="示例作者", category="商品",
               description="按行检查标题长度",api=1,action="text.check",permission="text.input",limit=60)
        validate(p)
        with (args.root/"community"/(args.id+".json")).open("x",encoding="utf-8") as f:
            print(json.dumps(p,ensure_ascii=False,indent=2),file=f)
    elif args.cmd=="release":
        release(args.root,args.out,args.key,args.revision,args.origin)
    else:
        for p in check(args.root,args.base,args.author):
            if args.cmd=="preview" and (not args.id or args.id==p["id"]):
                print(p["name"],"·",p["author"],"v"+p["version"],"\n",p["description"],"\n",p["action"],p["permission"])


if __name__=="__main__":
    main()
