def pytest_configure(config):
    config.addinivalue_line("markers", "container: needs rootless podman (slow); skip with -m 'not container'")
