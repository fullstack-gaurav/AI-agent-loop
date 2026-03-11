from apps.api.dependencies import create_application_dependencies


def test_job_and_scheduling_services_share_the_same_job_repository() -> None:
    dependencies = create_application_dependencies()

    assert dependencies.job_service.repository is dependencies.scheduling_service.job_repository


def test_service_graph_is_created_once_per_application_lifecycle() -> None:
    first_graph = create_application_dependencies()
    second_graph = create_application_dependencies()

    assert first_graph.job_service.repository is not second_graph.job_service.repository
