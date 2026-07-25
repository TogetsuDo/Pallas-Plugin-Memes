"""pytest 配置：注册 memes 包并预加载子模块，兼容 Pallas-Bot 根目录跑测。"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import nonebot

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
PKG_NAME = "memes"

try:
    nonebot.get_driver()
except ValueError:
    nonebot.init()


def ensure_memes_package() -> None:
    if PKG_NAME in sys.modules:
        return
    spec = importlib.util.spec_from_file_location(
        PKG_NAME,
        PLUGIN_ROOT / "__init__.py",
        submodule_search_locations=[str(PLUGIN_ROOT)],
    )
    if spec is None or spec.loader is None:
        raise ImportError("cannot load memes plugin package")
    module = importlib.util.module_from_spec(spec)
    sys.modules[PKG_NAME] = module
    spec.loader.exec_module(module)
    # pytest 在 rootdir=Bots 时可能把 __init__.py 当成顶层模块名 __init__
    sys.modules["__init__"] = module


def load_plugin_module(name: str) -> None:
    full_name = f"{PKG_NAME}.{name}"
    if full_name in sys.modules:
        flat = sys.modules.get(name)
        if flat is None:
            sys.modules[name] = sys.modules[full_name]
        return
    path = PLUGIN_ROOT / f"{name}.py"
    spec = importlib.util.spec_from_file_location(full_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load plugin module: {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    sys.modules[name] = module
    spec.loader.exec_module(module)


ensure_memes_package()

for _name in ("meme_client", "replies", "handlers_format", "resolve", "config"):
    load_plugin_module(_name)
