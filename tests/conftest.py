import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def bi():
    """Web/scripts/build-index.py（文件名带连字符，按路径加载）。"""
    return _load("build_index", "Web/scripts/build-index.py")


@pytest.fixture(scope="session")
def merger():
    return _load("merge_artifacts", ".github/scripts/merge_artifacts.py")


@pytest.fixture(scope="session")
def validator():
    return _load("validate_data", "Web/scripts/validate_data.py")

@pytest.fixture(scope="session")
def collector():
    return _load("collect_snapshot", ".github/scripts/collect_snapshot.py")
