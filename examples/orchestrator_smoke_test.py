"""Scheduler-launched SDK smoke test; leaves a constant and queue for inspection."""

from uuid import uuid4

from OpenOrchestrator.database import db_util
from OpenOrchestrator.database.queues import QueueStatus
from OpenOrchestrator.orchestrator_connection.connection import OrchestratorConnection


def main() -> None:
    """Exercise logging, constants, credentials, and queue operations."""
    connection = OrchestratorConnection.create_connection_from_args()
    test_id = uuid4().hex
    constant_name = f"OO_SMOKE_CONSTANT_{test_id}"
    credential_name = f"OO_SMOKE_CREDENTIAL_{test_id}"
    queue_name = f"OO_SMOKE_QUEUE_{test_id}"

    connection.log_trace(f"Smoke test {test_id} started.")
    assert not connection.is_trigger_pausing()

    db_util.create_constant(constant_name, "before")
    assert connection.get_constant(constant_name).value == "before"
    connection.update_constant(constant_name, "after")
    assert connection.get_constant(constant_name).value == "after"

    db_util.create_credential(credential_name, "smoke-user", "synthetic-smoke-password")
    try:
        credential = connection.get_credential(credential_name)
        assert credential.username == "smoke-user"
        assert credential.password == "synthetic-smoke-password"

        connection.update_credential(credential_name, "updated-smoke-user", "updated-synthetic-password")
        credential = connection.get_credential(credential_name)
        assert credential.username == "updated-smoke-user"
        assert credential.password == "updated-synthetic-password"
        assert db_util.get_credential(credential_name, decrypt_password=False).password != credential.password
    finally:
        db_util.delete_credential(credential_name)

    element = connection.create_queue_element(
        queue_name,
        reference=test_id,
        data='{"check": "queue"}',
        created_by="OpenOrchestrator smoke test",
    )

    next_element = connection.get_next_queue_element(queue_name, reference=test_id)
    assert next_element is not None
    assert next_element.id == element.id
    assert next_element.status == QueueStatus.IN_PROGRESS

    connection.set_queue_element_status(next_element.id, QueueStatus.DONE)
    completed = connection.get_queue_elements(queue_name, status=QueueStatus.DONE)
    assert len(completed) == 1
    assert completed[0].id == element.id

    connection.bulk_create_queue_elements(
        queue_name,
        references=(f"{test_id}-bulk-1", f"{test_id}-bulk-2"),
        data=("bulk test 1", "bulk test 2"),
        created_by="OpenOrchestrator smoke test",
    )
    all_elements = connection.get_queue_elements(queue_name)
    assert len(all_elements) == 3

    connection.log_info(
        "Smoke test passed: constants, encrypted credentials, queue operations, and logging."
    )

    print("OpenOrchestrator smoke test passed.")


if __name__ == "__main__":
    main()
