"""Python CLI Prover 与 HTTP 客户端。

私钥只在本地生成并保存在用户目录（默认 ``~/.zk-auth/terminals/``），服务端
与仓库均不接触私钥。每次认证重新随机生成承诺随机数 r（修复模式）。

用法：
    python -m zk_auth.prover keygen   --terminal-id T001 [--key-dir ~/.zk-auth/terminals]
    python -m zk_auth.prover register --terminal-id T001 --key-dir ... --url http://127.0.0.1:8000
    python -m zk_auth.prover auth     --terminal-id T001 --key-dir ... --url http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import requests

from . import params

DEFAULT_KEY_DIR = os.path.join(os.path.expanduser("~"), ".zk-auth", "terminals")


class ClientError(Exception):
    """服务端返回业务错误时抛出。"""


# ---------------------------------------------------------------------------
# HTTP 客户端
# ---------------------------------------------------------------------------


def _request(method: str, url: str, **kwargs: Any) -> dict:
    try:
        resp = requests.request(method, url, timeout=30, **kwargs)
    except requests.RequestException as exc:
        raise ClientError(f"request failed: {exc}") from exc
    if resp.status_code >= 400:
        try:
            body = resp.json()
            raise ClientError(f"{body.get('error', 'ERROR')}: {body.get('message', '')}")
        except ValueError:
            raise ClientError(f"HTTP {resp.status_code}: {resp.text[:200]}") from None
    return resp.json()


def register(base_url: str, terminal_id: str, public_key_hex: str) -> dict:
    return _request(
        "POST",
        f"{base_url.rstrip('/')}/api/register",
        json={"terminal_id": terminal_id, "public_key": public_key_hex},
    )


def auth_start(base_url: str, terminal_id: str, R_hex: str) -> dict:
    return _request(
        "POST",
        f"{base_url.rstrip('/')}/api/auth/start",
        json={"terminal_id": terminal_id, "R": R_hex},
    )


def auth_verify(base_url: str, session_id: str, terminal_id: str, s_hex: str) -> dict:
    return _request(
        "POST",
        f"{base_url.rstrip('/')}/api/auth/verify",
        json={"session_id": session_id, "terminal_id": terminal_id, "s": s_hex},
    )


def run_auth(base_url: str, terminal_id: str, x: int) -> dict:
    """执行一次完整认证闭环（每次生成新的 r）。"""
    r = params.random_scalar_nonzero()
    R = params.commit(r)
    start = auth_start(base_url, terminal_id, params.int_to_hex(R))
    c = int(start["c"], 16)
    s = params.compute_response(r, c, x)
    return auth_verify(base_url, start["session_id"], terminal_id, params.int_to_hex(s))


# ---------------------------------------------------------------------------
# 密钥文件（仅在客户端本地保存）
# ---------------------------------------------------------------------------


def key_file_path(key_dir: str, terminal_id: str) -> str:
    return os.path.join(key_dir, f"{terminal_id}.json")


def save_key(key_dir: str, terminal_id: str, x: int, y: int) -> str:
    os.makedirs(key_dir, exist_ok=True)
    path = key_file_path(key_dir, terminal_id)
    data = {
        "terminal_id": terminal_id,
        "private_key": params.int_to_hex(x),
        "public_key": params.int_to_hex(y),
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    os.chmod(path, 0o600)
    return path


def load_key(key_dir: str, terminal_id: str) -> dict:
    path = key_file_path(key_dir, terminal_id)
    if not os.path.exists(path):
        raise ClientError(f"key file not found: {path}")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--terminal-id", required=True, help="终端标识")
    p.add_argument("--key-dir", default=DEFAULT_KEY_DIR, help="密钥文件目录（客户端本地）")
    p.add_argument("--url", default="http://127.0.0.1:8000", help="服务端 base URL")


def _cmd_keygen(args: argparse.Namespace) -> int:
    x, y = params.generate_keypair()
    path = save_key(args.key_dir, args.terminal_id, x, y)
    print(f"terminal_id: {args.terminal_id}")
    print(f"public_key : {params.int_to_hex(y)}")
    print(f"key file   : {path}")
    return 0


def _cmd_register(args: argparse.Namespace) -> int:
    data = load_key(args.key_dir, args.terminal_id)
    result = register(args.url, args.terminal_id, data["public_key"])
    print(json.dumps(result, indent=2))
    return 0


def _cmd_auth(args: argparse.Namespace) -> int:
    data = load_key(args.key_dir, args.terminal_id)
    x = params.hex_to_int(data["private_key"])
    result = run_auth(args.url, args.terminal_id, x)
    print(json.dumps(result, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="zk-auth", description="Schnorr ZK 认证 CLI Prover")
    sub = parser.add_subparsers(dest="command", required=True)

    p_keygen = sub.add_parser("keygen", help="生成并本地保存密钥对")
    p_keygen.add_argument("--terminal-id", required=True)
    p_keygen.add_argument("--key-dir", default=DEFAULT_KEY_DIR)
    p_keygen.set_defaults(func=_cmd_keygen)

    p_reg = sub.add_parser("register", help="向服务端注册公钥")
    _add_common(p_reg)
    p_reg.set_defaults(func=_cmd_register)

    p_auth = sub.add_parser("auth", help="执行一次完整认证")
    _add_common(p_auth)
    p_auth.set_defaults(func=_cmd_auth)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ClientError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
