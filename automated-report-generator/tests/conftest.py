import pytest

from reporter.sample_data import make


@pytest.fixture
def sample_dir(tmp_path):
    folder = tmp_path / "input"
    make(folder)
    return folder
