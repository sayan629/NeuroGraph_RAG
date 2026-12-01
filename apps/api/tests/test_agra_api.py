from app.main import create_app


def test_agra_routes_are_registered_in_openapi():
    paths = create_app().openapi()["paths"]
    assert "/api/v1/agra/run" in paths
    assert "/api/v1/agra/replay" in paths
    assert "/api/v1/agra/runs" in paths
    assert "/api/v1/agra/runs/{run_id}" in paths
    assert "/api/v1/agra/runs/{run_id}/trace" in paths
    assert "/api/v1/agra/config" in paths
    assert "/api/v1/agra/health" in paths
