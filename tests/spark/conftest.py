import pytest


@pytest.fixture(scope="session")
def spark():
    from contoso_lake.spark import local_session

    s = local_session("tests", memory="1g")
    yield s
    s.stop()
