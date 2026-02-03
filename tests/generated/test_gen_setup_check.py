from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from src.setup_check import (
    check_cache_access,
    check_config_files,
    check_denylist_load,
    check_dependencies,
    check_directories,
    check_python_version,
    check_run_id_propagation,
)


@pytest.fixture
def mock_os_environ():
    with patch("os.environ") as mock_env:
        yield mock_env


@pytest.fixture
def mock_yaml_load():
    with patch("yaml.safe_load") as mock_load:
        yield mock_load


class TestSetupCheck:
    def test_check_python_version(self):
        with patch("sys.version_info", (3, 9)):
            assert check_python_version()

    def test_check_dependencies(self, monkeypatch):
        with patch("importlib.util.find_spec", return_value=True):
            assert check_dependencies()

    @pytest.mark.parametrize("env_var", ["VO3LK3R_RUN_ID", "VO3LKR_RUN_ID"])
    def test_check_run_id_propagation(self, monkeypatch, env_var):
        with patch("os.environ", {"VO3LK3R_RUN_ID": "123", env_var: "123"}):
            assert check_run_id_propagation()

    @pytest.mark.parametrize("project_root", ["/path/to/project"])
    def test_check_denylist_load(self, monkeypatch, project_root):
        with patch("src.config.settings", MagicMock(denylist=[])), patch("sys.path", ["/path/to/project"]):
            assert check_denylist_load(Path(project_root))

    @pytest.mark.parametrize("config_path", ["/path/to/project"])
    def test_check_config_files(self, monkeypatch, config_path):
        with (
            patch("src.setup_check.Path.exists", return_value=True),
            patch("yaml.safe_load", return_value={}),
            patch("builtins.open", mock_open(read_data="")),
        ):
            assert check_config_files(Path(config_path))

    @pytest.mark.parametrize("project_root", ["/path/to/project"])
    def test_check_directories(self, monkeypatch, project_root):
        with (
            patch("src.setup_check.Path.exists", return_value=True),
            patch("src.setup_check.Path.mkdir", return_value=None),
            patch("src.setup_check.Path.is_dir", return_value=True),
            patch("os.access", return_value=True),
            patch("src.setup_check.Path.touch", return_value=None),
            patch("src.setup_check.Path.unlink", return_value=None),
        ):
            assert check_directories(Path(project_root))

    @pytest.mark.parametrize("cache_dir", ["/path/to/project"])
    def test_check_cache_access(self, monkeypatch, cache_dir):
        with (
            patch("src.setup_check.Path.exists", return_value=True),
            patch("src.setup_check.Path.mkdir", return_value=None),
            patch("src.setup_check.Path.write_text", return_value=None),
            patch("src.setup_check.Path.unlink", return_value=None),
            patch("os.access", return_value=True),
        ):
            assert check_cache_access(Path(cache_dir))
