from unittest.mock import patch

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
        with patch("sys.version_info", return_value=(3, 7)):
            assert not check_python_version()

    def test_check_dependencies(self, monkeypatch):
        with patch("importlib.util.find_spec") as mock_find_spec:
            mock_find_spec.return_value = None
            assert not check_dependencies()

    @pytest.mark.parametrize("env_var", ["VO3LK3R_RUN_ID", "VO3LKR_RUN_ID"])
    def test_check_run_id_propagation(self, monkeypatch, env_var):
        with patch("os.environ", {"VO3LK3R_RUN_ID": "123"}), patch.dict("os.environ", {env_var: "456"}):
            assert check_run_id_propagation()

    @pytest.mark.parametrize("project_root", ["/path/to/project"])
    def test_check_denylist_load(self, monkeypatch, project_root):
        with patch("src.config.settings.denylist", return_value=[]), patch("sys.path", ["/path/to/project"]):
            assert check_denylist_load(project_root)

    @pytest.mark.parametrize("config_path", ["/path/to/meta_governor_config.yaml"])
    def test_check_config_files(self, monkeypatch, config_path):
        with patch("Path.exists", return_value=True), patch("yaml.safe_load", return_value={}):
            assert check_config_files(config_path)

    @pytest.mark.parametrize("project_root", ["/path/to/project"])
    def test_check_directories(self, monkeypatch, project_root):
        with patch("Path.mkdir", return_value=None), patch("os.access", return_value=True):
            assert check_directories(project_root)

    @pytest.mark.parametrize("cache_dir", ["/path/to/.cache"])
    def test_check_cache_access(self, monkeypatch, cache_dir):
        with patch("os.access", return_value=True):
            assert check_cache_access(cache_dir)
